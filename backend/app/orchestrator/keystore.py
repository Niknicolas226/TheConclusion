import threading
import time
from typing import Callable, Optional

# Bring-your-own-key secrets live ONLY here: in memory, for a short time, never in the database,
# the cache, the logs or a report. A restart drops them, and the orphaned debate is marked failed.
# This is single-process on purpose; do not move it to Redis without encrypting the values.


class KeyStore:
    def __init__(self, ttl_s: int = 1800, clock: Callable[[], float] = time.monotonic):
        self.ttl = ttl_s
        self._clock = clock
        self._items: dict[str, tuple[float, dict]] = {}
        self._lock = threading.Lock()

    def put(self, session_id: str, secret: dict) -> None:
        with self._lock:
            self._sweep()
            self._items[session_id] = (self._clock() + self.ttl, secret)

    def get(self, session_id: str) -> Optional[dict]:
        with self._lock:
            self._sweep()
            item = self._items.get(session_id)
            return item[1] if item else None

    def take(self, session_id: str) -> Optional[dict]:
        with self._lock:
            self._sweep()
            item = self._items.pop(session_id, None)
            return item[1] if item else None

    def drop(self, session_id: str) -> None:
        with self._lock:
            self._items.pop(session_id, None)

    def _sweep(self) -> None:
        now = self._clock()
        for sid in [s for s, (exp, _) in self._items.items() if exp <= now]:
            del self._items[sid]


keystore = KeyStore()
