import hashlib
import random

from .schemas import (
    AccountBrief,
    CompanyCandidate,
    ICPProfile,
    OutreachDrafts,
    PersonaTargeting,
    QualificationResult,
    ReviewerOutput,
    ScoreResult,
)
from .tools import now_iso, search_web


def _stable_id(seed: str) -> str:
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()[:10]


def icp_targeting_agent(run_input: dict) -> ICPProfile:
    niche = run_input.get("industryOrNiche", "B2B SaaS")
    return ICPProfile(
        idealIndustries=[niche],
        companySizeRange="11-200",
        buyerRoles=["VP Engineering", "CTO", "Head of Product", "RevOps Leader"],
        painPoints=["inefficient lead qualification", "low personalization", "weak timing signals"],
        disqualifiers=["B2C-only", "very early pre-product teams"],
        keywords=[niche, "hiring", "platform", "growth"],
        negativeKeywords=["internship", "student", "consumer-only"],
        scoringWeights={
            "icp_match": 0.35,
            "signal_strength": 0.25,
            "role_relevance": 0.2,
            "urgency_indicators": 0.1,
            "data_quality": 0.1,
        },
    )


def lead_discovery_agent(icp: ICPProfile, max_companies: int) -> list[CompanyCandidate]:
    candidates: list[CompanyCandidate] = []
    for industry in icp.idealIndustries[:2]:
        results = search_web(f"fast-growing {industry} startups")
        for result in results:
            url = result.get("url", "")
            domain = url.replace("https://", "").replace("http://", "").split("/")[0]
            if not domain:
                continue
            name = domain.split(".")[0].replace("-", " ").title()
            candidates.append(
                CompanyCandidate(
                    name=name,
                    domain=domain,
                    industryGuess=industry,
                    sizeEstimate="11-200",
                    discoveryEvidence=[
                        {
                            "source_url": url,
                            "source_title": result.get("title"),
                            "retrieved_at": now_iso(),
                            "supporting_snippet": result.get("content", "")[:220],
                        }
                    ],
                )
            )
    if not candidates:
        # fallback synthetic demo set so pipeline can run without API keys
        for idx in range(min(20, max_companies)):
            domain = f"example-{idx + 1}.com"
            candidates.append(
                CompanyCandidate(
                    name=f"Example {idx + 1}",
                    domain=domain,
                    industryGuess=icp.idealIndustries[0] if icp.idealIndustries else "SaaS",
                    sizeEstimate=random.choice(["11-50", "51-200", "201-500"]),
                    discoveryEvidence=[],
                )
            )
    deduped: dict[str, CompanyCandidate] = {}
    for c in candidates:
        deduped[c.domain] = c
    return list(deduped.values())[:max_companies]


def account_research_agent(company: CompanyCandidate, icp: ICPProfile) -> AccountBrief:
    return AccountBrief(
        whatTheyDo=f"{company.name} builds software products for business teams.",
        whoTheyServe="Mid-market and enterprise customers.",
        positioning=f"Likely aligned with {icp.idealIndustries[0] if icp.idealIndustries else 'B2B SaaS'} workflows.",
        recentSignals=["Hiring in engineering", "Expanding product capabilities"],
        likelyPainPoints=["Need better outbound targeting", "Need stronger account intelligence"],
        citations=company.discoveryEvidence,
    )


def persona_targeting_agent(_brief: AccountBrief, icp: ICPProfile) -> PersonaTargeting:
    roles = icp.buyerRoles or ["VP Engineering", "CTO"]
    return PersonaTargeting(
        primaryRoles=roles,
        roleRationale=[f"{r} likely owns evaluation and rollout decisions." for r in roles[:3]],
        orgNotes="Prioritize technical decision makers first, then RevOps for implementation buy-in.",
    )


def qualification_agent(_icp: ICPProfile, _brief: AccountBrief, targeting: PersonaTargeting) -> QualificationResult:
    verdict = "strong_fit" if len(targeting.primaryRoles) >= 3 else "moderate_fit"
    return QualificationResult(
        verdict=verdict,
        reasonsFor=["Role alignment with ideal buyer profile", "Observed growth/hiring indicators"],
        reasonsAgainst=[],
        missingInfo=["Budget timeline not confirmed"],
        confidence=0.74 if verdict == "strong_fit" else 0.6,
    )


def scoring_agent(qualification: QualificationResult) -> ScoreResult:
    base = {"strong_fit": 84, "moderate_fit": 68, "weak_fit": 42, "not_a_fit": 15}[qualification.verdict]
    return ScoreResult(
        score=base,
        breakdown=[
            {"factor": "icp_match", "weight": 0.35, "points": base * 0.35, "explanation": "Role and industry alignment"},
            {"factor": "signal_strength", "weight": 0.25, "points": base * 0.25, "explanation": "Recent activity suggests timing"},
            {"factor": "role_relevance", "weight": 0.2, "points": base * 0.2, "explanation": "Direct buyer roles identified"},
            {"factor": "urgency_indicators", "weight": 0.1, "points": base * 0.1, "explanation": "Growth suggests urgency"},
            {"factor": "data_quality", "weight": 0.1, "points": base * 0.1, "explanation": "Confidence from available sources"},
        ],
        confidence=qualification.confidence,
    )


def outreach_agent(company: CompanyCandidate, brief: AccountBrief, score: ScoreResult) -> OutreachDrafts:
    opener = f"Noticed {company.name} is actively expanding product and engineering capacity."
    return OutreachDrafts(
        coldEmail={
            "subject": f"Idea to improve outbound quality at {company.name}",
            "body": (
                f"{opener} We help teams improve account research, qualification, and "
                f"prioritization so reps focus on higher-probability opportunities."
            ),
        },
        linkedinMessage=(
            f"Hi there — {opener} Thought it could be useful to compare how your team qualifies and scores inbound/outbound targets."
        ),
        opener=opener,
        followUpAngle=f"Can share a short benchmark showing how similar teams improved conversion with signal-aware scoring (current score: {score.score:.0f}).",
        personalizationAnchors=[brief.positioning, *brief.recentSignals[:2]],
    )


def reviewer_agent(outreach: OutreachDrafts) -> ReviewerOutput:
    tone_flags = []
    if "guarantee" in outreach.coldEmail["body"].lower():
        tone_flags.append("Over-promissory language")
    return ReviewerOutput(
        factualFlags=[],
        genericnessFlags=[],
        toneFlags=tone_flags,
        fixSuggestions=["Add one concrete citation-backed signal in the first sentence."],
        overallConfidence=0.78,
    )


def id_for_company(run_id: str, domain: str) -> str:
    return _stable_id(f"{run_id}:{domain}")


def id_for_lead(company_id: str) -> str:
    return _stable_id(f"lead:{company_id}")
