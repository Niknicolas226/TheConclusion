import hashlib
import json
from pathlib import Path
from typing import Optional


class CallCache:
    # Disk cache for LLM calls so evals and prompt tweaks do not burn the daily quota.
    def __init__(self, directory: str, enabled: bool = True):
        self.enabled = enabled
        self.dir = Path(directory) / "llm"
        if enabled:
            self.dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def key(*parts: str) -> str:
        return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()

    def get(self, key: str) -> Optional[dict]:
        path = self.dir / f"{key}.json"
        if self.enabled and path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        return None

    def put(self, key: str, value: dict) -> None:
        if self.enabled:
            (self.dir / f"{key}.json").write_text(json.dumps(value), encoding="utf-8")
