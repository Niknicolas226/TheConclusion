import httpx


async def hn_search(query: str, n: int = 4) -> list[dict]:
    params = {"query": query, "tags": "story", "hitsPerPage": n}
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get("https://hn.algolia.com/api/v1/search", params=params)
        if resp.status_code != 200:
            return []
        out = []
        for hit in resp.json().get("hits", []):
            title = hit.get("title") or ""
            if not title:
                continue
            out.append(
                {
                    "title": title,
                    "url": f"https://news.ycombinator.com/item?id={hit['objectID']}",
                    "snippet": f"{title} ({hit.get('points', 0)} points, {hit.get('num_comments', 0)} comments)",
                    "meta": {"points": hit.get("points", 0), "comments": hit.get("num_comments", 0)},
                }
            )
        return out
    except Exception:
        return []
