from typing import Literal

from pydantic import BaseModel, Field


class Citation(BaseModel):
    source_url: str
    source_title: str | None = None
    retrieved_at: str
    supporting_snippet: str


class ICPProfile(BaseModel):
    idealIndustries: list[str] = Field(default_factory=list)
    companySizeRange: str = "11-200"
    buyerRoles: list[str] = Field(default_factory=list)
    painPoints: list[str] = Field(default_factory=list)
    disqualifiers: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    negativeKeywords: list[str] = Field(default_factory=list)
    scoringWeights: dict[str, float] = Field(default_factory=dict)


class CompanyCandidate(BaseModel):
    name: str
    domain: str
    industryGuess: str | None = None
    sizeEstimate: str | None = None
    discoveryEvidence: list[Citation] = Field(default_factory=list)


class AccountBrief(BaseModel):
    whatTheyDo: str
    whoTheyServe: str
    positioning: str
    recentSignals: list[str] = Field(default_factory=list)
    likelyPainPoints: list[str] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)


class PersonaTargeting(BaseModel):
    primaryRoles: list[str] = Field(default_factory=list)
    roleRationale: list[str] = Field(default_factory=list)
    orgNotes: str = ""


class QualificationResult(BaseModel):
    verdict: Literal["strong_fit", "moderate_fit", "weak_fit", "not_a_fit"]
    reasonsFor: list[str] = Field(default_factory=list)
    reasonsAgainst: list[str] = Field(default_factory=list)
    missingInfo: list[str] = Field(default_factory=list)
    confidence: float = 0.5


class ScoreResult(BaseModel):
    score: float
    breakdown: list[dict] = Field(default_factory=list)
    confidence: float = 0.5


class OutreachDrafts(BaseModel):
    coldEmail: dict[str, str]
    linkedinMessage: str
    opener: str
    followUpAngle: str
    personalizationAnchors: list[str] = Field(default_factory=list)


class ReviewerOutput(BaseModel):
    factualFlags: list[str] = Field(default_factory=list)
    genericnessFlags: list[str] = Field(default_factory=list)
    toneFlags: list[str] = Field(default_factory=list)
    fixSuggestions: list[str] = Field(default_factory=list)
    overallConfidence: float = 0.5
