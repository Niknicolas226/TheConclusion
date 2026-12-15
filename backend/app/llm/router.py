import asyncio
import json
import os
import random
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

from pydantic import BaseModel

from app.llm.base import InvalidOutput, LLMError, LLMResult, Provider, RateLimited
from app.llm.cache import CallCache
from app.llm.secrets import redact

TraceFn = Callable[[dict], None]


class AllProvidersFailed(LLMError):
    pass


class DailyCapReached(LLMError):
    pass


class DailyCap:
    # Hard daily request cap. Thread-safe inside one process and written atomically.
    # With several workers or hosts, move this counter into the database.
    def __init__(self, directory: str, cap: int):
        self.cap = cap
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def _path(self) -> Path:
        day = datetime.now(timezone.utc).date().isoformat()
        return self.dir / f"usage-{day}.json"

    def _read(self) -> int:
        try:
            return int(json.loads(self._path().read_text())["n"])
        except (FileNotFoundError, ValueError, KeyError):
            return 0

    def used(self) -> int:
        with self._lock:
            return self._read()

    def take(self) -> None:
        with self._lock:
            n = self._read()
            if n >= self.cap:
                raise DailyCapReached(f"daily request cap of {self.cap} reached")
            path = self._path()
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"n": n + 1}))
            os.replace(tmp, path)


class Router:
    # chains maps a role ("supporter", "judge", ...) or a family ("debater", "judge") to providers.
    # A role chain wins over its family chain, so the old two-family setup keeps working.
    def __init__(
        self,
        chains: dict[str, list[Provider]],
        cache: CallCache,
        cap: DailyCap,
        retries: int = 2,
        secrets: Optional[list[str]] = None,
        sleep=asyncio.sleep,
    ):
        self.chains = chains
        self.cache = cache
        self.cap = cap
        self.retries = retries
        self.secrets = secrets or []
        self._sleep = sleep

    def _providers(self, family: str, role: str, pin: Optional[int]) -> list[Provider]:
        providers = list(self.chains.get(role) or self.chains.get(family, []))
        if pin is not None and len(providers) > 1:
            k = pin % len(providers)  # voter i starts on provider i, the rest stay as fallback
            providers = providers[k:] + providers[:k]
        return providers

    async def complete(
        self,
        family: str,
        role: str,
        system: str,
        user: str,
        schema: type[BaseModel],
        *,
        max_tokens: int,
        temperature: float,
        salt: str = "",
        prompt_hash: str = "",
        pin: Optional[int] = None,
        trace: Optional[TraceFn] = None,
    ) -> LLMResult:
        def emit(provider, attempt, status, started, result=None, error=""):
            if trace is None:
                return
            trace(
                {
                    "role": role,
                    "provider": provider.name,
                    "model": provider.model,
                    "attempt": attempt,
                    "status": status,
                    "latency_ms": int((time.monotonic() - started) * 1000),
                    "input_tokens": result.input_tokens if result else 0,
                    "output_tokens": result.output_tokens if result else 0,
                    "error": redact(error, self.secrets)[:300],
                    "cache_hit": False,
                }
            )

        providers = self._providers(family, role, pin)
        if not providers:
            raise AllProvidersFailed(f"no providers configured for role '{role}'")

        # The chain is part of the key, so changing a role's model never returns another model's answer.
        chain_id = ",".join(f"{p.name}:{p.model}" for p in providers)
        key = CallCache.key(family, role, chain_id, prompt_hash, salt, schema.__name__, system, user)
        hit = self.cache.get(key)
        if hit:
            if trace:
                trace(
                    {
                        "role": role, "provider": hit["provider"], "model": hit["model"], "attempt": 0,
                        "status": "cache_hit", "latency_ms": 0, "input_tokens": 0, "output_tokens": 0,
                        "error": "", "cache_hit": True,
                    }
                )
            return LLMResult(
                parsed=schema.model_validate(hit["parsed"]),
                provider=hit["provider"],
                model=hit["model"],
                cache_hit=True,
            )

        errors: list[str] = []
        for provider in providers:
            for attempt in range(1, self.retries + 2):
                self.cap.take()
                started = time.monotonic()
                try:
                    result = await provider.complete(
                        system, user, schema, max_tokens=max_tokens, temperature=temperature
                    )
                except RateLimited as exc:
                    emit(provider, attempt, "rate_limited", started, error=str(exc))
                    delay = exc.retry_after if exc.retry_after is not None else (2**attempt + random.random())
                    await self._sleep(min(delay, 30))
                    continue
                except InvalidOutput as exc:
                    emit(provider, attempt, "invalid_output", started, error=str(exc))
                    continue
                except LLMError as exc:
                    emit(provider, attempt, "error", started, error=str(exc))
                    errors.append(f"{provider.name}: {redact(str(exc), self.secrets)}")
                    break
                emit(provider, attempt, "ok", started, result=result)
                self.cache.put(
                    key,
                    {
                        "parsed": result.parsed.model_dump(),
                        "provider": result.provider,
                        "model": result.model,
                    },
                )
                return result
            errors.append(f"{provider.name}: gave up after retries")
        raise AllProvidersFailed("; ".join(errors))
