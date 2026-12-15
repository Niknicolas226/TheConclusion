from app.llm.cache import CallCache
from app.llm.mock import MockProvider
from app.llm.registry import chains_from_assignment, parse_assignment
from app.llm.router import DailyCap, Router
from app.orchestrator.debate import DebateOptions, run_pipeline
from app.schemas.models import Brief

BRIEF = Brief(title="Mixed idea", description="A tool that does something useful for developers every day.")
SPEC = {
    "supporter": {"provider": "openai", "model": "gpt-x"},
    "opposer": {"provider": "anthropic", "model": "claude-x"},
    "judge": {"provider": "gemini", "model": "gemini-x"},
    "voter": [
        {"provider": "openai", "model": "gpt-x"},
        {"provider": "anthropic", "model": "claude-x"},
        {"provider": "gemini", "model": "gemini-x"},
    ],
}
KEYS = {"openai": "sk-aaaaaaaaaaa", "anthropic": "sk-ant-bbbbbbbb", "gemini": "AIzaSyCCCCCCCCCCCCCCCCCCC"}


class NamedMock(MockProvider):
    def __init__(self, ref):
        super().__init__()
        self.name, self.model = ref.provider, ref.model


def mixed_router(tmp_path):
    assignment = parse_assignment(SPEC, KEYS)
    return Router(
        chains_from_assignment(assignment, NamedMock),
        CallCache(str(tmp_path), enabled=False),
        DailyCap(str(tmp_path), 10**6),
    )


async def test_each_role_runs_on_its_assigned_provider(tmp_path):
    report = await run_pipeline(BRIEF, DebateOptions(rounds=1, n_votes=3), mixed_router(tmp_path))
    mu = report["models_used"]
    assert mu["supporter"].startswith("openai/") and mu["opposer"].startswith("anthropic/")
    assert mu["judge"].startswith("gemini/") and mu["neutral"].startswith("gemini/")
    assert mu["tester"].startswith("openai/")  # defaults to the supporter's model
    assert mu["entailment"].startswith("openai/")  # helper roles share one assignment


async def test_voters_are_spread_across_providers(tmp_path):
    report = await run_pipeline(BRIEF, DebateOptions(rounds=1, n_votes=3), mixed_router(tmp_path))
    v = report["verdict"]
    assert sorted(v["voter_providers"]) == ["anthropic", "gemini", "openai"] and v["voter_diversity"] == 3
    assert report["models_used"]["voter"].count("/") == 3


async def test_single_family_run_is_flagged_as_a_limitation(tmp_path):
    same = {r: {"provider": "groq", "model": "m"} for r in ("supporter", "opposer", "judge")}
    assignment = parse_assignment(same, {"groq": "gsk_aaaaaaaaaa"})
    router = Router(
        chains_from_assignment(assignment, NamedMock), CallCache(str(tmp_path), enabled=False),
        DailyCap(str(tmp_path), 10**6),
    )
    report = await run_pipeline(BRIEF, DebateOptions(rounds=1, n_votes=3), router)
    assert report["verdict"]["voter_diversity"] == 1
    assert any("one provider (groq)" in x for x in report["scoreboard"]["limitations"])
