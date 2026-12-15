import re
from dataclasses import dataclass
from typing import Callable, Optional

from app.llm.cache import CallCache
from app.llm.router import DailyCap, Router

MAIN_ROLES = ("supporter", "opposer", "neutral", "judge", "voter", "tester")
HELPER = "helper"  # one assignment shared by the small utility roles below
HELPER_ROLES = ("clarifier", "scope", "entailment", "curator", "queries", "pivot", "baseline")
REQUIRED = ("supporter", "opposer", "judge")
MAX_VOTERS = 5
KEY_RE = re.compile(r"^\S{8,300}$")
MODEL_RE = re.compile(r"^[A-Za-z0-9][\w./:@-]{0,79}$")

# Base URLs are the providers' documented OpenAI-compatible endpoints at the time of writing.
# Verify them, and the model ids, before relying on them. Custom base URLs are deliberately not
# supported in hosted mode: a user-chosen URL would let the server call internal addresses.
PROVIDERS: dict[str, dict] = {
    "openai": {"kind": "openai_compat", "base_url": "https://api.openai.com/v1", "token_param": "max_completion_tokens"},
    "groq": {"kind": "openai_compat", "base_url": "https://api.groq.com/openai/v1"},
    "openrouter": {"kind": "openai_compat", "base_url": "https://openrouter.ai/api/v1"},
    "mistral": {"kind": "openai_compat", "base_url": "https://api.mistral.ai/v1"},
    "deepseek": {"kind": "openai_compat", "base_url": "https://api.deepseek.com/v1"},
    "together": {"kind": "openai_compat", "base_url": "https://api.together.xyz/v1"},
    "gemini": {"kind": "gemini"},
    "anthropic": {"kind": "anthropic"},
}


@dataclass(frozen=True)
class ModelRef:
    provider: str
    model: str

    def label(self) -> str:
        return f"{self.provider}/{self.model}"


def _ref(spec, where: str) -> ModelRef:
    if not isinstance(spec, dict):
        raise ValueError(f"{where}: expected an object with provider and model")
    provider = str(spec.get("provider", "")).lower()
    model = str(spec.get("model", "")).strip()
    if provider not in PROVIDERS:
        raise ValueError(f"{where}: unknown provider '{provider}'")
    if not MODEL_RE.match(model):
        raise ValueError(f"{where}: invalid model id")
    return ModelRef(provider, model)


def parse_assignment(raw, keys: dict, *, server_keys: Optional[dict] = None) -> dict[str, list[ModelRef]]:
    # Validates a role -> model assignment and returns it with defaults filled in.
    # keys are user-supplied; server_keys are only used for assignments that come from your own .env.
    server_keys = server_keys or {}
    if not isinstance(raw, dict):
        raise ValueError("models must be an object")
    if not isinstance(keys, dict) or not all(isinstance(v, str) for v in keys.values()):
        raise ValueError("keys must map provider names to strings")
    unknown = [r for r in raw if r not in MAIN_ROLES and r != HELPER]
    if unknown:
        raise ValueError(f"unknown roles: {unknown}")
    missing = [r for r in REQUIRED if r not in raw]
    if missing:
        raise ValueError(f"assign at least {', '.join(REQUIRED)} (missing {missing})")
    out: dict[str, list[ModelRef]] = {}
    for role, spec in raw.items():
        if role == "voter":
            specs = spec if isinstance(spec, list) else [spec]
            if not 1 <= len(specs) <= MAX_VOTERS:
                raise ValueError(f"voter: give between 1 and {MAX_VOTERS} models")
            out[role] = [_ref(s, f"voter[{i}]") for i, s in enumerate(specs)]
        else:
            if isinstance(spec, list):
                raise ValueError(f"{role}: only voter accepts a list")
            out[role] = [_ref(spec, role)]
    out.setdefault("neutral", list(out["judge"]))
    out.setdefault("voter", list(out["judge"]))
    out.setdefault("tester", list(out["supporter"]))
    out.setdefault(HELPER, list(out["supporter"]))
    for provider in {ref.provider for refs in out.values() for ref in refs}:
        user_key = keys.get(provider, "")
        if user_key and not KEY_RE.match(user_key):
            raise ValueError(f"API key for '{provider}' looks malformed")
        if not user_key and not server_keys.get(provider):
            raise ValueError(f"missing API key for provider '{provider}'")
    return out


def summarize(assignment: dict[str, list[ModelRef]]) -> dict:
    # Safe to store and show: model names only, never keys.
    providers = {ref.provider for refs in assignment.values() for ref in refs}
    debaters = {assignment["supporter"][0].provider, assignment["opposer"][0].provider}
    return {
        "roles": {role: [ref.label() for ref in refs] for role, refs in assignment.items()},
        "distinct_providers": len(providers),
        "single_provider": len(providers) == 1,
        "judge_independent_of_debaters": assignment["judge"][0].provider not in debaters,
        "voter_providers": sorted({ref.provider for ref in assignment["voter"]}),
    }


def chains_from_assignment(assignment: dict[str, list[ModelRef]], make: Callable[[ModelRef], object]) -> dict:
    built: dict[ModelRef, object] = {}

    def get(ref: ModelRef):
        if ref not in built:
            built[ref] = make(ref)
        return built[ref]

    chains = {role: [get(r) for r in refs] for role, refs in assignment.items() if role != HELPER}
    for role in HELPER_ROLES:
        chains[role] = [get(r) for r in assignment[HELPER]]
    return chains


def make_provider(ref: ModelRef, key: str):
    # Imports are lazy so this module (and its tests) load without the HTTP client installed.
    spec = PROVIDERS[ref.provider]
    if spec["kind"] == "gemini":
        from app.llm.providers.gemini import GeminiProvider

        return GeminiProvider(key, ref.model)
    if spec["kind"] == "anthropic":
        from app.llm.providers.anthropic import AnthropicProvider

        return AnthropicProvider(key, ref.model)
    from app.llm.providers.openai_compat import OpenAICompatProvider

    return OpenAICompatProvider(
        ref.provider, spec["base_url"], key, ref.model, token_param=spec.get("token_param", "max_tokens")
    )


def build_session_router(settings, assignment: dict[str, list[ModelRef]], keys: dict, make=None) -> Router:
    # One router per debate that uses the caller's own keys. No disk cache (nothing from this run is
    # kept), no shared daily cap (the caller pays for their own requests), keys redacted from all logs.
    make_fn = make or (lambda ref: make_provider(ref, keys[ref.provider]))
    return Router(
        chains=chains_from_assignment(assignment, make_fn),
        cache=CallCache(settings.cache_dir, enabled=False),
        cap=DailyCap(settings.cache_dir, 10**12),
        secrets=list(keys.values()),
    )
