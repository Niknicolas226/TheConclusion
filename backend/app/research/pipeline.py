import asyncio
from typing import Optional
from urllib.parse import urlparse

from app.config import get_settings
from app.evaluation.sources import normalize_url
from app.research.evidence import Evidence, clean
from app.research.fetch import fetch_text
from app.research.search import web_search
from app.research.sources.github import github_readme, github_search
from app.research.sources.hn import hn_search
from app.research.sources.npm import npm_search
from app.schemas.models import Brief

MAX_EVIDENCE = 16


def _short(text: str, n: int) -> str:
    return " ".join(text.split()[:n])


def make_queries(brief: Brief) -> dict:
    # Rule-based fallback. With SMART_QUERIES on, a model writes the web queries instead.
    title = _short(brief.title, 6)
    desc = _short(brief.description, 10)
    return {
        "web": [
            f"{title} alternatives competitors",
            f"{desc} existing tools",
            f"{title} open source github",
            f"{title} problems complaints reddit",
        ],
        "short": title,
    }


MOCK_TEXT = (
    "Developers report spending hours each week on repetitive tooling tasks "
    "that existing products only partly solve."
)


def mock_evidence() -> list[Evidence]:
    return [
        Evidence(
            id="E1",
            url="https://example.com/developer-tooling-report",
            title="Developer tooling report",
            snippet=MOCK_TEXT,
            page_text=MOCK_TEXT + " Most teams still rely on manual scripts.",
            source_type="web",
        ),
        Evidence(
            id="E2",
            url="https://github.com/example/existing-tool",
            title="example/existing-tool",
            snippet="An open-source tool that covers part of this problem.",
            source_type="github",
            meta={"stars": 420, "last_push": "2026-09-01T00:00:00Z", "license": "MIT"},
        ),
        Evidence(
            id="E3",
            url="https://news.ycombinator.com/item?id=1",
            title="Show HN: a similar project",
            snippet="Show HN: a similar project (87 points, 40 comments)",
            source_type="hn",
        ),
    ]


def _classify(url: str, default: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    return "pypi" if host.endswith("pypi.org") else default


async def research(brief: Brief, queries: Optional[list[str]] = None) -> list[Evidence]:
    if get_settings().mock_mode:
        return mock_evidence()
    q = make_queries(brief)
    web_queries = list(queries or q["web"]) + [f"site:pypi.org {q['short']}"]
    web_batches, gh, hn, npm = await asyncio.gather(
        asyncio.gather(*[web_search(x) for x in web_queries]),
        github_search(q["short"]),
        hn_search(q["short"]),
        npm_search(q["short"]),
    )
    items: list[tuple[str, dict]] = []
    for batch in web_batches:
        items += [(_classify(r["url"], "web"), r) for r in batch]
    items += [("github", r) for r in gh[:4]]
    items += [("hn", r) for r in hn[:3]]
    items += [("npm", r) for r in npm[:3]]

    evidence: list[Evidence] = []
    seen: set[str] = set()
    for source_type, row in items:
        key = normalize_url(row["url"])
        if not key or key in seen:
            continue
        seen.add(key)
        evidence.append(
            Evidence(
                id=f"E{len(evidence) + 1}",
                url=row["url"],
                title=clean(row["title"])[:140],
                snippet=clean(row.get("snippet", ""))[:400],
                source_type=source_type,
                meta=row.get("meta", {}),
            )
        )
        if len(evidence) >= MAX_EVIDENCE:
            break

    top_web = [e for e in evidence if e.source_type == "web"][:3]
    top_gh = [e for e in evidence if e.source_type == "github"][:3]
    web_texts, readmes = await asyncio.gather(
        asyncio.gather(*[fetch_text(e.url) for e in top_web]),
        asyncio.gather(*[github_readme(e.title) for e in top_gh]),
    )
    for ev, text in list(zip(top_web, web_texts)) + list(zip(top_gh, readmes)):
        ev.page_text = clean(text)
    return evidence
