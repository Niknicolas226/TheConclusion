import json
import re
from dataclasses import dataclass
from typing import Optional, Protocol

from pydantic import BaseModel, ValidationError


@dataclass
class LLMResult:
    parsed: BaseModel
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    cache_hit: bool = False


class LLMError(Exception):
    pass


class InvalidOutput(LLMError):
    pass


class RateLimited(LLMError):
    def __init__(self, message: str = "rate limited", retry_after: Optional[float] = None):
        super().__init__(message)
        self.retry_after = retry_after


class Provider(Protocol):
    name: str
    model: str

    async def complete(
        self, system: str, user: str, schema: type[BaseModel], *, max_tokens: int, temperature: float
    ) -> LLMResult: ...


def parse_json(text: str, schema: type[BaseModel]) -> BaseModel:
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t)
    if not t.startswith("{"):
        start, end = t.find("{"), t.rfind("}")
        if start != -1 and end > start:
            t = t[start : end + 1]
    try:
        return schema.model_validate(json.loads(t))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise InvalidOutput(str(exc)[:300]) from exc
