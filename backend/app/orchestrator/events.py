import asyncio
from collections import defaultdict
from typing import AsyncIterator

# In-memory event bus behind the SSE endpoint. Polling stays as the fallback, so a lost event
# is never fatal. One process only; use Redis pub/sub if you ever run several workers.

END = {"type": "end"}


class EventBus:
    def __init__(self, max_queue: int = 200):
        self._subs: dict[str, set[asyncio.Queue]] = defaultdict(set)
        self._max = max_queue

    def publish(self, session_id: str, event: dict) -> None:
        for q in list(self._subs.get(session_id, ())):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                pass  # a slow client loses events and catches up by polling

    def close(self, session_id: str) -> None:
        self.publish(session_id, END)

    async def subscribe(self, session_id: str) -> AsyncIterator[dict]:
        q: asyncio.Queue = asyncio.Queue(maxsize=self._max)
        self._subs[session_id].add(q)
        try:
            while True:
                event = await q.get()
                yield event
                if event is END:
                    return
        finally:
            self._subs[session_id].discard(q)
            if not self._subs[session_id]:
                self._subs.pop(session_id, None)


bus = EventBus()
