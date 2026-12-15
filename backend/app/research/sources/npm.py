import httpx


async def npm_search(query: str, n: int = 4) -> list[dict]:
    # PyPI has no public search API, so Python packages are found via web search (site:pypi.org).
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get("https://registry.npmjs.org/-/v1/search", params={"text": query, "size": n})
        if resp.status_code != 200:
            return []
        out = []
        for obj in resp.json().get("objects", []):
            pkg = obj.get("package", {})
            name = pkg.get("name")
            if not name:
                continue
            out.append(
                {
                    "title": name,
                    "url": (pkg.get("links") or {}).get("npm") or f"https://www.npmjs.com/package/{name}",
                    "snippet": pkg.get("description") or "",
                    "meta": {"version": pkg.get("version", ""), "date": pkg.get("date", "")},
                }
            )
        return out
    except Exception:
        return []
