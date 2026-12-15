import time

import httpx
from pydantic import BaseModel

from app.llm.base import LLMError, LLMResult, RateLimited, parse_json

# Some OpenAI reasoning models reject a custom temperature. Verify against the current OpenAI docs.
NO_TEMPERATURE_PREFIXES = ("o1", "o3", "o4", "gpt-5")


class OpenAICompatProvider:
    # Works for OpenAI, Groq, OpenRouter, Mistral, DeepSeek, Together: all expose /chat/completions.
    def __init__(
        self,
        name: str,
        base_url: str,
        api_key: str,
        model: str,
        json_mode: bool = True,
        token_param: str = "max_tokens",
    ):
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.json_mode = json_mode
        self.token_param = token_param  # OpenAI newer models want "max_completion_tokens"

    async def complete(
        self, system: str, user: str, schema: type[BaseModel], *, max_tokens: int, temperature: float
    ) -> LLMResult:
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            self.token_param: max_tokens,
        }
        if not (self.name == "openai" and self.model.startswith(NO_TEMPERATURE_PREFIXES)):
            body["temperature"] = temperature
        if self.json_mode:
            body["response_format"] = {"type": "json_object"}
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        started = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                resp = await client.post(f"{self.base_url}/chat/completions", json=body, headers=headers)
        except httpx.HTTPError as exc:
            raise LLMError(f"{self.name} network error: {exc}") from exc
        if resp.status_code == 429:
            retry_after = resp.headers.get("retry-after")
            raise RateLimited(f"{self.name} 429", float(retry_after) if retry_after else None)
        if resp.status_code >= 400:
            raise LLMError(f"{self.name} HTTP {resp.status_code}: {resp.text[:200]}")
        data = resp.json()
        try:
            text = data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError) as exc:
            raise LLMError(f"{self.name} unexpected response shape") from exc
        usage = data.get("usage", {})
        parsed = parse_json(text, schema)
        return LLMResult(
            parsed=parsed,
            provider=self.name,
            model=self.model,
            input_tokens=usage.get("prompt_tokens", 0),
            output_tokens=usage.get("completion_tokens", 0),
            latency_ms=int((time.monotonic() - started) * 1000),
        )
