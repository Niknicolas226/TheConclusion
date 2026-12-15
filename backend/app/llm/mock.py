import re

from pydantic import BaseModel

from app.llm.base import LLMResult

# matches the evidence format produced by orchestrator/context.py
_EVIDENCE_ROW = re.compile(r"\[(E\d+)\][^\n]*\| (https?://\S+)\ntext: ([^\n]*)")
_CLAIM_ROW = re.compile(r"^(c\d+) \| claim:", re.M)  # produced by evaluation/entailment.py
_CANDIDATE_ROW = re.compile(r"^(E\d+) \|", re.M)  # produced by research/competitors.py

CRITERIA_KEYS = ["problem_severity", "existing_alternatives", "build_effort", "adoption_path", "sustainability"]


class MockProvider:
    # Deterministic fake model so the whole pipeline and the tests run with no API keys.
    name = "mock"
    model = "mock-1"

    def __init__(self) -> None:
        self.calls = 0
        self.vote_calls = 0

    async def complete(
        self, system: str, user: str, schema: type[BaseModel], *, max_tokens: int, temperature: float
    ) -> LLMResult:
        self.calls += 1
        data = self._canned(schema.__name__, user)
        return LLMResult(
            parsed=schema.model_validate(data),
            provider=self.name,
            model=self.model,
            input_tokens=len(user) // 4,
            output_tokens=200,
            latency_ms=5,
        )

    def _canned(self, name: str, user: str) -> dict:
        if name == "DebaterOutput":
            claims = [
                {
                    "id": "c1",
                    "text": "The target users describe this pain and rely on manual workarounds.",
                    "support": "assumption",
                    "strength": "medium",
                }
            ]
            match = _EVIDENCE_ROW.search(user)
            if match:
                quote = " ".join(match.group(3).split()[:8])
                claims.append(
                    {
                        "id": "c2",
                        "text": "Existing coverage of this space suggests real demand.",
                        "support": "source",
                        "source_url": match.group(2),
                        "quote": quote,
                        "strength": "medium",
                    }
                )
            # deliberately bad claim so verification is exercised in every mock run
            claims.append(
                {
                    "id": "c3",
                    "text": "A statistic that was invented by the model.",
                    "support": "source",
                    "source_url": "https://example.invalid/not-in-evidence",
                    "quote": "this exact sentence does not appear anywhere",
                    "strength": "low",
                }
            )
            responds = ["c1"] if "ROUND 2" in user else []
            return {"claims": claims, "responds_to": responds, "key_question": "Will users switch?"}
        if name == "NeutralOutput":
            return {
                "facts": ["Several alternatives exist."],
                "assumptions": ["Users will pay.", "Distribution through communities works."],
                "missing_evidence": ["Evidence of willingness to pay."],
                "proposed_tests": ["Ask 15 target users how they solve this today."],
                "lean": "validate_first",
            }
        if name == "JudgeOutput":
            bands = ["medium", "medium", "high", "low", "medium"]
            return {
                "criteria": {k: {"band": b, "reason": f"Mock reason for {k}."} for k, b in zip(CRITERIA_KEYS, bands)},
                "unresolved": ["How do the first 100 users find it?"],
                "strongest_for": "Clear pain point for a reachable group.",
                "strongest_against": "Existing alternatives cover most of the need.",
            }
        if name == "VoterOutput":
            verdicts = ["validate_first", "validate_first", "proceed"]
            self.vote_calls += 1
            return {
                "verdict": verdicts[(self.vote_calls - 1) % 3],
                "reasons": ["Mock reason."],
                "would_change_if": ["Evidence of paid demand appears."],
            }
        if name == "TesterOutput":
            return {
                "assumption": "Target users will pay for this.",
                "test": "Post a README and landing page, then message 30 target developers.",
                "cost": "0 USD",
                "time": "5 days",
                "pass_signal": "At least 5 of 30 ask for access.",
                "fail_signal": "Fewer than 2 of 30 reply.",
            }
        if name == "ClarifierOutput":
            return {"questions": ["Who exactly is the first user?", "What do they do today instead?"]}
        if name == "ScopeOutput":
            return {"in_scope": True, "reason": "A software idea."}
        if name == "QueriesOutput":
            return {"queries": ["mock tool alternatives", "mock tool github open source"]}
        if name == "EntailmentOutput":
            return {"results": [{"id": cid, "supports": "yes", "reason": "Mock."} for cid in _CLAIM_ROW.findall(user)]}
        if name == "CuratorOutput":
            return {
                "items": [
                    {"evidence_id": eid, "is_product": True, "overlap": "medium"}
                    for eid in _CANDIDATE_ROW.findall(user)
                ]
            }
        if name == "PivotOutput":
            return {"pivots": [{"title": "Narrow to one ecosystem", "why": "Smaller, reachable audience.",
                                "first_test": "Post in one community and count replies."}]}
        if name == "BaselineOutput":
            return {
                "verdict": "validate_first",
                "pros": ["Real pain point."],
                "cons": ["Crowded space."],
                "next_steps": ["Talk to users."],
            }
        raise ValueError(f"mock has no fixture for {name}")
