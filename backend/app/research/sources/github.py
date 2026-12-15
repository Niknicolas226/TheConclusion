import re

import httpx

from app.config import get_settings

_NAME = re.compile(r"^[\w.-]+/[\w.-]+$")


def _headers(accept: str) -> dict:
    headers = {"Accept": accept, "User-Agent": "TheConclusionBot"}
    token = get_settings().github_token
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


async def github_search(query: str, n: int = 5) -> list[dict]:
    params = {"q": query, "sort": "stars", "order": "desc", "per_page": n}
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                "https://api.github.com/search/repositories",
                params=params,
                headers=_headers("application/vnd.github+json"),
            )
        if resp.status_code != 200:
            return []
        out = []
        for item in resp.json().get("items", []):
            out.append(
                {
                    "title": item["full_name"],
                    "url": item["html_url"],
                    "snippet": item.get("description") or "",
                    "meta": {
                        "stars": item.get("stargazers_count", 0),
                        "last_push": item.get("pushed_at", ""),
                        "license": (item.get("license") or {}).get("spdx_id"),
                        "open_issues": item.get("open_issues_count", 0),
                    },
                }
            )
        return out
    except Exception:
        return []


async def github_readme(full_name: str, max_chars: int = 4000) -> str:
    # README text gives claims about GitHub competitors something real to be checked against.
    if not _NAME.match(full_name):
        return ""
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"https://api.github.com/repos/{full_name}/readme",
                headers=_headers("application/vnd.github.raw+json"),
            )
        return resp.text[:max_chars] if resp.status_code == 200 else ""
    except Exception:
        return ""
