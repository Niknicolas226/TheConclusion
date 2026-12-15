import time

import httpx
from pydantic import BaseModel

from app.llm.base import InvalidOutput, LLMError, LLMResult, RateLimited, parse_json

ANTHROPIC_VERSION = "2023-06-01"


class AnthropicProvider:
    # Claude Messages API. There is no JSON mode, so the prompt asks for one JSON object and
    # parse_json strips fences. Verify the model id and parameter rules in the Anthropic console.
    name = "anthropic"

    def __init__(self, api_key: str, model: str, base_url: str = "https://api.anthropic.com/v1"):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    @staticmethod
    def build_body(model: str, system: str, user: str, max_tokens: int, temperature: float) -> dict:
        return {
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        }

    @staticmethod
    def extract_text(data: dict) -> str:
        blocks = data.get("content") or []
        return "".join(b.get("text", "") for b in blocks if b.get("type") == "text")

    async def complete(
        self, system: str, user: str, schema: type[BaseModel], *, max_tokens: int, temperature: float
    ) -> LLMResult:
        body = self.build_body(self.model, system, user, max_tokens, temperature)
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": ANTHROPIC_VERSION,
            "content-type": "application/json",
        }
        started = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=90) as client:
                resp = await client.post(f"{self.base_url}/messages", json=body, headers=headers)
        except httpx.HTTPError as exc:
            raise LLMError(f"anthropic network error: {exc}") from exc
        if resp.status_code in (429, 529):  # 529 = overloaded
            retry_after = resp.headers.get("retry-after")
            raise RateLimited(f"anthropic {resp.status_code}", float(retry_after) if retry_after else None)
        if resp.status_code >= 400:
            raise LLMError(f"anthropic HTTP {resp.status_code}: {resp.text[:200]}")
        data = resp.json()
        text = self.extract_text(data)
        if not text:
            raise InvalidOutput("empty anthropic response")
        usage = data.get("usage", {})
        parsed = parse_json(text, schema)
        return LLMResult(
            parsed=parsed,
            provider=self.name,
            model=self.model,
            input_tokens=usage.get("input_tokens", 0),
            output_tokens=usage.get("output_tokens", 0),
            latency_ms=int((time.monotonic() - started) * 1000),
        )
