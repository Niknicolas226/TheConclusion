from app.agents.base import Agent
from app.schemas.models import (
    BaselineOutput,
    ClarifierOutput,
    CuratorOutput,
    DebaterOutput,
    EntailmentOutput,
    JudgeOutput,
    NeutralOutput,
    PivotOutput,
    QueriesOutput,
    ScopeOutput,
    TesterOutput,
    VoterOutput,
)

# "debater" family = Groq chain, "judge" family = Gemini chain (independent model family) in the default
# setup. With a role assignment (bring-your-own-keys or ROLE_ASSIGNMENT) the router uses the per-role
# chain first and only falls back to the family chain when a role has none.
ROLES = {
    "clarifier": Agent("clarifier", ClarifierOutput, "debater", 0.4),
    "scope": Agent("scope", ScopeOutput, "debater", 0.0),
    "queries": Agent("queries", QueriesOutput, "debater", 0.4),
    "curator": Agent("curator", CuratorOutput, "debater", 0.1),
    "supporter": Agent("supporter", DebaterOutput, "debater", 0.6),
    "opposer": Agent("opposer", DebaterOutput, "debater", 0.6),
    "entailment": Agent("entailment", EntailmentOutput, "judge", 0.0),
    "neutral": Agent("neutral", NeutralOutput, "debater", 0.3),
    "tester": Agent("tester", TesterOutput, "debater", 0.4),
    "pivot": Agent("pivot", PivotOutput, "debater", 0.7),
    "judge": Agent("judge", JudgeOutput, "judge", 0.2),
    "voter": Agent("voter", VoterOutput, "judge", 0.5),
    "baseline": Agent("baseline", BaselineOutput, "debater", 0.4),
}
