import pytest

from app.config import Settings
from app.llm.base import LLMResult
from app.llm.providers.anthropic import AnthropicProvider
from app.llm.registry import (
    HELPER_ROLES, ModelRef, build_session_router, chains_from_assignment, parse_assignment, summarize,
)
from app.schemas.models import ClarifierOutput

SPEC = {
    "supporter": {"provider": "openai", "model": "gpt-4o-mini"},
    "opposer": {"provider": "anthropic", "model": "claude-sonnet-4-5"},
    "judge": {"provider": "gemini", "model": "gemini-2.5-flash"},
}
KEYS = {"openai": "sk-test-aaaaaaaa", "anthropic": "sk-ant-bbbbbbbb", "gemini": "AIzaCccccccccccccccccccc"}


def test_defaults_fill_the_roles_left_out():
    a = parse_assignment(SPEC, KEYS)
    assert a["neutral"] == a["judge"] and a["voter"] == a["judge"]
    assert a["tester"] == a["supporter"] and a["helper"] == a["supporter"]


def test_voter_list_gives_one_model_per_vote():
    spec = {**SPEC, "voter": [SPEC["supporter"], SPEC["opposer"], SPEC["judge"]]}
    a = parse_assignment(spec, KEYS)
    assert [r.provider for r in a["voter"]] == ["openai", "anthropic", "gemini"]


def test_required_roles_and_unknown_roles():
    with pytest.raises(ValueError, match="missing"):
        parse_assignment({"supporter": SPEC["supporter"]}, KEYS)
    with pytest.raises(ValueError, match="unknown roles"):
        parse_assignment({**SPEC, "boss": SPEC["judge"]}, KEYS)


def test_unknown_provider_bad_model_id_and_lists_outside_voter():
    with pytest.raises(ValueError, match="unknown provider"):
        parse_assignment({**SPEC, "judge": {"provider": "evil", "model": "m"}}, KEYS)
    with pytest.raises(ValueError, match="invalid model id"):
        parse_assignment({**SPEC, "judge": {"provider": "gemini", "model": "x; rm -rf /"}}, KEYS)
    with pytest.raises(ValueError, match="only voter accepts a list"):
        parse_assignment({**SPEC, "judge": [SPEC["judge"]]}, KEYS)
    with pytest.raises(ValueError, match="between 1 and 5"):
        parse_assignment({**SPEC, "voter": [SPEC["judge"]] * 6}, KEYS)


def test_missing_or_malformed_keys_are_rejected():
    with pytest.raises(ValueError, match="missing API key for provider 'anthropic'"):
        parse_assignment(SPEC, {"openai": KEYS["openai"], "gemini": KEYS["gemini"]})
    with pytest.raises(ValueError, match="malformed"):
        parse_assignment(SPEC, {**KEYS, "openai": "has space in it"})
    with pytest.raises(ValueError, match="keys must map"):
        parse_assignment(SPEC, {"openai": 123})


def test_server_keys_can_stand_in_for_user_keys():
    a = parse_assignment(SPEC, {}, server_keys=KEYS)
    assert a["judge"][0] == ModelRef("gemini", "gemini-2.5-flash")


def test_summary_never_contains_keys_and_reports_independence():
    s = summarize(parse_assignment(SPEC, KEYS))
    assert s["distinct_providers"] == 3 and s["judge_independent_of_debaters"] is True
    assert "sk-" not in str(s) and "AIza" not in str(s)
    same = {r: {"provider": "groq", "model": "m"} for r in ("supporter", "opposer", "judge")}
    s2 = summarize(parse_assignment(same, {"groq": "gsk_aaaaaaaaaa"}))
    assert s2["single_provider"] is True and s2["judge_independent_of_debaters"] is False


class Fake:
    def __init__(self, ref):
        self.name, self.model = ref.provider, ref.model

    async def complete(self, system, user, schema, *, max_tokens, temperature):
        return LLMResult(parsed=schema(questions=[f"from {self.name}"]), provider=self.name, model=self.model)


def test_chains_share_one_provider_object_per_model_and_cover_helpers():
    a = parse_assignment(SPEC, KEYS)
    chains = chains_from_assignment(a, Fake)
    assert chains["neutral"][0] is chains["judge"][0]
    assert all(chains[r][0] is chains["supporter"][0] for r in HELPER_ROLES)


async def test_session_router_uses_the_role_chain_and_never_caches(tmp_path):
    settings = Settings(cache_dir=str(tmp_path), mock_mode=False)
    router = build_session_router(settings, parse_assignment(SPEC, KEYS), KEYS, make=Fake)
    res = await router.complete("debater", "opposer", "s", "u", ClarifierOutput, max_tokens=10, temperature=0.1)
    assert res.provider == "anthropic"
    res = await router.complete("judge", "judge", "s", "u", ClarifierOutput, max_tokens=10, temperature=0.1)
    assert res.provider == "gemini"
    assert router.cache.enabled is False and set(router.secrets) == set(KEYS.values())


def test_anthropic_request_and_response_shapes():
    body = AnthropicProvider.build_body("m", "sys", "usr", 100, 0.3)
    assert body["system"] == "sys" and body["messages"] == [{"role": "user", "content": "usr"}]
    assert body["max_tokens"] == 100
    data = {"content": [{"type": "thinking", "text": "x"}, {"type": "text", "text": "{\"a\": 1}"}]}
    assert AnthropicProvider.extract_text(data) == "{\"a\": 1}"
    assert AnthropicProvider.extract_text({}) == ""
