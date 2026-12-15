import asyncio


def _ddg(query: str, n: int) -> list[dict]:
    try:
        from ddgs import DDGS  # package name changed from duckduckgo_search; verify on install

        rows = DDGS().text(query, max_results=n)
    except Exception:
        return []
    return [
        {"title": r.get("title", ""), "url": r.get("href", ""), "snippet": r.get("body", "")}
        for r in rows or []
        if r.get("href")
    ]


async def web_search(query: str, n: int = 5) -> list[dict]:
    # Swap this one function to move to Tavily or Brave without touching anything else.
    return await asyncio.to_thread(_ddg, query, n)
