import pytest

from app.llm.base import LLMResult, RateLimited
from app.llm.cache import CallCache
from app.llm.router import AllProvidersFailed, DailyCap, Router
from app.schemas.models import ClarifierOutput


class Flaky:
    name, model = "flaky", "m1"

    def __init__(self, fail_times):
        self.fail_times = fail_times
        self.calls = 0

    async def complete(self, system, user, schema, *, max_tokens, temperature):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise RateLimited("429", retry_after=0)
        return LLMResult(parsed=schema(questions=["q"]), provider=self.name, model=self.model)


def make_router(provider, tmp_path, cap=100):
    return Router({"debater": [provider]}, CallCache(str(tmp_path), enabled=False), DailyCap(str(tmp_path), cap))


async def test_backoff_then_success(tmp_path):
    provider = Flaky(fail_times=2)
    router = make_router(provider, tmp_path)
    result = await router.complete("debater", "r", "s", "u", ClarifierOutput, max_tokens=10, temperature=0.1)
    assert result.parsed.questions == ["q"] and provider.calls == 3


async def test_gives_up_when_every_attempt_fails(tmp_path):
    router = make_router(Flaky(fail_times=99), tmp_path)
    with pytest.raises(AllProvidersFailed):
        await router.complete("debater", "r", "s", "u", ClarifierOutput, max_tokens=10, temperature=0.1)


async def test_daily_cap_is_enforced(tmp_path):
    router = make_router(Flaky(fail_times=0), tmp_path, cap=1)
    await router.complete("debater", "r", "s", "u", ClarifierOutput, max_tokens=10, temperature=0.1)
    with pytest.raises(Exception, match="daily request cap"):
        await router.complete("debater", "r", "s", "u2", ClarifierOutput, max_tokens=10, temperature=0.1)
