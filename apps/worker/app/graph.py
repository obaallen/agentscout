from __future__ import annotations

from dataclasses import dataclass
from typing import TypedDict

from langgraph.graph import END, StateGraph
from sqlalchemy import select

from .agents import (
    account_research_agent,
    icp_targeting_agent,
    id_for_company,
    id_for_lead,
    lead_discovery_agent,
    outreach_agent,
    persona_targeting_agent,
    qualification_agent,
    reviewer_agent,
    scoring_agent,
)
from .config import settings
from .db import SessionLocal
from .models import Company, Lead, Run, RunStatus
from .schemas import ICPProfile


class PipelineState(TypedDict, total=False):
    run_id: str
    run_input: dict
    icp: dict
    company_ids: list[str]
    ranked_company_ids: list[str]
    error: str


@dataclass
class PipelineResult:
    ok: bool
    error: str | None = None


def _load_run(state: PipelineState) -> PipelineState:
    with SessionLocal() as db:
        run = db.get(Run, state["run_id"])
        if not run:
            return {**state, "error": "Run not found"}
        run.status = RunStatus.RUNNING
        db.commit()
        return {**state, "run_input": run.input}


def _icp_node(state: PipelineState) -> PipelineState:
    icp = icp_targeting_agent(state["run_input"])
    return {**state, "icp": icp.model_dump()}


def _discovery_node(state: PipelineState) -> PipelineState:
    icp = ICPProfile.model_validate(state["icp"])
    candidates = lead_discovery_agent(
        icp=icp,
        max_companies=settings.max_companies_per_run,
    )
    company_ids: list[str] = []
    with SessionLocal() as db:
        for candidate in candidates:
            company_id = id_for_company(state["run_id"], candidate.domain)
            company = db.get(Company, company_id)
            if not company:
                company = Company(
                    id=company_id,
                    runId=state["run_id"],
                    name=candidate.name,
                    domain=candidate.domain,
                    industry=candidate.industryGuess,
                    sizeEstimate=candidate.sizeEstimate,
                    rawDiscovery={"discoveryEvidence": [c.model_dump() for c in candidate.discoveryEvidence]},
                )
                db.add(company)
            else:
                company.name = candidate.name
                company.industry = candidate.industryGuess
                company.sizeEstimate = candidate.sizeEstimate
                company.rawDiscovery = {"discoveryEvidence": [c.model_dump() for c in candidate.discoveryEvidence]}
            company_ids.append(company_id)
        db.commit()
    return {**state, "company_ids": company_ids}


def _research_persona_score_node(state: PipelineState) -> PipelineState:
    ranked: list[tuple[str, float]] = []
    with SessionLocal() as db:
        companies = db.scalars(select(Company).where(Company.runId == state["run_id"])).all()
        for company in companies:
            candidate_like = type(
                "CandidateLike",
                (),
                {
                    "name": company.name,
                    "domain": company.domain,
                    "industryGuess": company.industry,
                    "sizeEstimate": company.sizeEstimate,
                    "discoveryEvidence": [],
                },
            )()
            icp = ICPProfile.model_validate(state["icp"])
            brief = account_research_agent(candidate_like, icp)
            persona = persona_targeting_agent(brief, icp)
            qualification = qualification_agent(icp, brief, persona)
            score = scoring_agent(qualification)

            lead_id = id_for_lead(company.id)
            lead = db.get(Lead, lead_id)
            if not lead:
                lead = Lead(id=lead_id, companyId=company.id)
                db.add(lead)
            lead.accountSummary = f"{brief.whatTheyDo} {brief.positioning}"
            lead.signals = {"recentSignals": brief.recentSignals, "citations": [c.model_dump() for c in brief.citations]}
            lead.targetRoles = persona.model_dump()
            lead.qualification = qualification.verdict
            lead.score = score.score
            lead.scoreBreakdown = score.model_dump()
            lead.confidenceNotes = f"Qualification confidence: {qualification.confidence:.2f}"
            ranked.append((company.id, score.score))
        db.commit()
    ranked_company_ids = [company_id for company_id, _ in sorted(ranked, key=lambda x: x[1], reverse=True)]
    return {**state, "ranked_company_ids": ranked_company_ids}


def _outreach_review_node(state: PipelineState) -> PipelineState:
    top_company_ids = state.get("ranked_company_ids", [])[: settings.outreach_top_n]
    with SessionLocal() as db:
        for idx, company_id in enumerate(top_company_ids, start=1):
            company = db.get(Company, company_id)
            if not company:
                continue
            lead = db.get(Lead, id_for_lead(company.id))
            if not lead:
                continue
            candidate_like = type(
                "CandidateLike",
                (),
                {"name": company.name, "domain": company.domain, "industryGuess": company.industry, "sizeEstimate": company.sizeEstimate},
            )()
            brief_like = type("BriefLike", (), {"positioning": lead.accountSummary or "", "recentSignals": ["Hiring", "Expansion"]})()
            score_like = type("ScoreLike", (), {"score": lead.score or 0.0})()
            outreach = outreach_agent(candidate_like, brief_like, score_like)
            review = reviewer_agent(outreach)
            lead.outreach = outreach.model_dump()
            lead.reviewNotes = review.model_dump()
            lead.rankOrder = idx
        run = db.get(Run, state["run_id"])
        if run:
            run.status = RunStatus.COMPLETED
            run.error = None
        db.commit()
    return state


def _failure_node(state: PipelineState) -> PipelineState:
    with SessionLocal() as db:
        run = db.get(Run, state["run_id"])
        if run:
            run.status = RunStatus.FAILED
            run.error = state.get("error", "unknown error")
            db.commit()
    return state


def build_graph():
    workflow = StateGraph(PipelineState)
    workflow.add_node("load_run", _load_run)
    workflow.add_node("icp", _icp_node)
    workflow.add_node("discovery", _discovery_node)
    workflow.add_node("research_persona_score", _research_persona_score_node)
    workflow.add_node("outreach_review", _outreach_review_node)
    workflow.add_node("failure", _failure_node)

    workflow.set_entry_point("load_run")

    workflow.add_conditional_edges(
        "load_run",
        lambda s: "failure" if s.get("error") else "icp",
        {"icp": "icp", "failure": "failure"},
    )
    workflow.add_edge("icp", "discovery")
    workflow.add_edge("discovery", "research_persona_score")
    workflow.add_edge("research_persona_score", "outreach_review")
    workflow.add_edge("outreach_review", END)
    workflow.add_edge("failure", END)
    return workflow.compile()


def run_pipeline(run_id: str) -> PipelineResult:
    graph = build_graph()
    result = graph.invoke({"run_id": run_id})
    if result.get("error"):
        return PipelineResult(ok=False, error=result["error"])
    return PipelineResult(ok=True)
