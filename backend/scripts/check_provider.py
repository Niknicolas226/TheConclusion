# Checkpoint R2: prove one provider and one model id work before you put them in a debate.
#   cd backend && python -m scripts.check_provider anthropic YOUR_MODEL_ID
# The key is read from the matching *_API_KEY variable in .env (for example ANTHROPIC_API_KEY).
import asyncio
import sys

from app.config import get_settings
from app.llm.registry import PROVIDERS, ModelRef, make_provider
from app.llm.secrets import redact
from app.schemas.models import ClarifierOutput


async def main(provider: str, model: str) -> int:
    keys = get_settings().server_keys()
    if provider not in PROVIDERS:
        print(f"unknown provider {provider!r}; choose from {', '.join(PROVIDERS)}")
        return 2
    if provider not in keys:
        print(f"no key found: set {provider.upper()}_API_KEY in backend/.env")
        return 2
    llm = make_provider(ModelRef(provider, model), keys[provider])
    try:
        result = await llm.complete(
            "Reply with one JSON object only.",
            'Return {"questions": ["a short question about developer tools"]}',
            ClarifierOutput, max_tokens=200, temperature=0.2,
        )
    except Exception as exc:  # show the failure class and message, with the key removed
        print("FAILED:", type(exc).__name__, redact(str(exc), list(keys.values())))
        return 1
    print("OK:", result.provider, result.model, f"{result.latency_ms} ms", result.parsed.questions)
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python -m scripts.check_provider PROVIDER MODEL_ID")
    sys.exit(asyncio.run(main(sys.argv[1], sys.argv[2])))
