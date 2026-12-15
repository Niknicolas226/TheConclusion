from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

Support = Literal["source", "assumption"]
Strength = Literal["high", "medium", "low"]
VerdictName = Literal["proceed", "validate_first", "dont_proceed"]
Band = Literal["low", "medium", "high"]
Entailment = Literal["yes", "partial", "no"]
Overlap = Literal["high", "medium", "low"]
ProjectType = Literal["library", "cli", "github_app", "extension", "dev_saas", "ai_agent", "other_software"]

# Developer-tools criteria. For every criterion, band "high" always means FAVOURABLE to the idea
# (for example existing_alternatives=high means few or weak alternatives).
CRITERIA = [
    "problem_severity",
    "existing_alternatives",
    "build_effort",
    "adoption_path",
    "sustainability",
]


class Brief(BaseModel):
    title: str
    description: str
    target_users: str = ""
    problem: str = ""
    project_type: ProjectType = "other_software"
    clarifications: list[dict] = Field(default_factory=list)  # [{"q": "...", "a": "..."}]

    def render(self) -> str:
        parts = [f"Title: {self.title}", f"Description: {self.description}", f"Project type: {self.project_type}"]
        if self.target_users:
            parts.append(f"Target users: {self.target_users}")
        if self.problem:
            parts.append(f"Problem: {self.problem}")
        for c in self.clarifications:
            parts.append(f"Clarification Q: {c.get('q', '')}\nA: {c.get('a', '')}")
        return "\n".join(parts)


class Claim(BaseModel):
    id: str
    text: str
    support: Support = "assumption"
    source_url: Optional[str] = None
    quote: Optional[str] = None
    strength: Strength = "medium"
    # set by the server, never trusted from the model:
    verified: bool = False
    downgrade_reason: Optional[str] = None
    entailment: Optional[Entailment] = None


class DebaterOutput(BaseModel):
    claims: list[Claim]
    responds_to: list[str] = Field(default_factory=list)
    key_question: str = ""


class ClarifierOutput(BaseModel):
    questions: list[str]


class ScopeOutput(BaseModel):
    in_scope: bool
    reason: str = ""


class QueriesOutput(BaseModel):
    queries: list[str]


class EntailmentItem(BaseModel):
    id: str
    supports: Entailment
    reason: str = ""


class EntailmentOutput(BaseModel):
    results: list[EntailmentItem]


class CuratorItem(BaseModel):
    evidence_id: str
    is_product: bool
    overlap: Overlap = "medium"


class CuratorOutput(BaseModel):
    items: list[CuratorItem]


class Pivot(BaseModel):
    title: str
    why: str
    first_test: str


class PivotOutput(BaseModel):
    pivots: list[Pivot]


class NeutralOutput(BaseModel):
    facts: list[str]
    assumptions: list[str]
    missing_evidence: list[str]
    proposed_tests: list[str] = Field(default_factory=list)
    lean: VerdictName


class Criterion(BaseModel):
    band: Band
    reason: str


class JudgeOutput(BaseModel):
    criteria: dict[str, Criterion]
    unresolved: list[str] = Field(default_factory=list)
    strongest_for: str = ""
    strongest_against: str = ""

    @model_validator(mode="after")
    def _all_criteria_present(self):
        missing = [k for k in CRITERIA if k not in self.criteria]
        if missing:
            raise ValueError(f"missing criteria: {missing}")
        return self


class VoterOutput(BaseModel):
    verdict: VerdictName
    reasons: list[str]
    would_change_if: list[str] = Field(default_factory=list)


class TesterOutput(BaseModel):
    assumption: str
    test: str
    cost: str
    time: str
    pass_signal: str
    fail_signal: str


class BaselineOutput(BaseModel):
    verdict: VerdictName
    pros: list[str]
    cons: list[str]
    next_steps: list[str]


class FinalVerdict(BaseModel):
    final: VerdictName
    vote_agreement: float
    n_votes: int
    votes: list[str]
    judge_lean: VerdictName
    neutral_lean: VerdictName
    disagreement: bool
    confidence_label: Literal["high", "medium", "low"]
    voter_providers: list[str] = Field(default_factory=list)
    voter_diversity: int = 1
