import json

from app.config import Settings
from app.llm.cache import CallCache
from app.llm.mock import MockProvider
from app.llm.providers.gemini import GeminiProvider
from app.llm.providers.openai_compat import OpenAICompatProvider
from app.llm.registry import chains_from_assignment, make_provider, parse_assignment
from app.llm.router import DailyCap, Router


def _from_role_assignment(settings: Settings) -> Router:
    # Mixed-family run using YOUR keys from .env: set ROLE_ASSIGNMENT to a JSON object.
    keys = settings.server_keys()
    assignment = parse_assignment(json.loads(settings.role_assignment), {}, server_keys=keys)
    return Router(
        chains=chains_from_assignment(assignment, lambda ref: make_provider(ref, keys[ref.provider])),
        cache=CallCache(settings.cache_dir),
        cap=DailyCap(settings.cache_dir, settings.daily_request_cap),
        secrets=list(keys.values()),
    )


def build_router(settings: Settings) -> Router:
    if settings.mock_mode:
        mock = MockProvider()
        return Router(
            chains={"debater": [mock], "judge": [mock]},
            cache=CallCache(settings.cache_dir, enabled=False),
            cap=DailyCap(settings.cache_dir, 10**9),
        )
    if settings.role_assignment.strip():
        return _from_role_assignment(settings)

    debater = []
    if settings.groq_api_key:
        debater.append(
            OpenAICompatProvider("groq", "https://api.groq.com/openai/v1", settings.groq_api_key, settings.groq_model)
        )
    if settings.openrouter_api_key:
        debater.append(
            OpenAICompatProvider(
                "openrouter", "https://openrouter.ai/api/v1", settings.openrouter_api_key, settings.openrouter_model
            )
        )
    if not debater:
        raise RuntimeError("Set GROQ_API_KEY (or OPENROUTER_API_KEY), or set MOCK_MODE=true")
    if settings.judge_provider == "groq":
        judge = list(debater)  # single-family ablation: judge and voter share the debaters' model
    elif settings.gemini_api_key:
        judge = [GeminiProvider(settings.gemini_api_key, settings.gemini_model)]
    else:
        raise RuntimeError("Set GEMINI_API_KEY for the judge/voter, or JUDGE_PROVIDER=groq")
    return Router(
        chains={"debater": debater, "judge": judge},
        cache=CallCache(settings.cache_dir),
        cap=DailyCap(settings.cache_dir, settings.daily_request_cap),
        secrets=list(settings.server_keys().values()),
    )
