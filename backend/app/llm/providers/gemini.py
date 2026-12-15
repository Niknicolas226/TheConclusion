import time

import httpx
from pydantic import BaseModel

from app.llm.base import InvalidOutput, LLMError, LLMResult, RateLimited, parse_json


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model

    async def complete(
        self, system: str, user: str, schema: type[BaseModel], *, max_tokens: int, temperature: float
    ) -> LLMResult:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "temperature": temperature,
                # thinking models can spend output budget on reasoning, so leave headroom
                "maxOutputTokens": max(max_tokens, 2048),
                "responseMimeType": "application/json",
            },
        }
        headers = {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}

        started = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=90) as client:
                resp = await client.post(url, json=body, headers=headers)
        except httpx.HTTPError as exc:
            raise LLMError(f"gemini network error: {exc}") from exc

        if resp.status_code == 429:
            raise RateLimited("gemini 429")
        if resp.status_code >= 400:
            raise LLMError(f"gemini HTTP {resp.status_code}: {resp.text[:200]}")

        data = resp.json()
        try:
            text = data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as exc:
            raise InvalidOutput("empty or blocked gemini response") from exc
        usage = data.get("usageMetadata", {})
        parsed = parse_json(text, schema)
        return LLMResult(
            parsed=parsed,
            provider=self.name,
            model=self.model,
            input_tokens=usage.get("promptTokenCount", 0),
            output_tokens=usage.get("candidatesTokenCount", 0),
            latency_ms=int((time.monotonic() - started) * 1000),
        )
