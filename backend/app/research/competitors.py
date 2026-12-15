from typing import Awaitable, Callable

from pydantic import BaseModel

from app.research.evidence import Evidence
from app.schemas.models import CuratorOutput


class Competitor(BaseModel):
    evidence_id: str
    name: str
    url: str
    what_it_does: str
    source_type: str
    activity_signal: str = ""
    stars: int = 0
    last_push: str = ""
    overlap: str = "unrated"  # high / medium / low once curated


def build_competitor_table(evidence: list[Evidence], limit: int = 8) -> list[Competitor]:
    # Rule-based and unfiltered: web results may be articles, not products. curate_competitors() cleans it.
    rows = []
    for e in evidence:
        if e.source_type not in ("github", "npm", "pypi", "web"):
            continue
        signal, stars, last_push = "", 0, ""
        if e.source_type == "github":
            stars = int(e.meta.get("stars", 0) or 0)
            last_push = str(e.meta.get("last_push", ""))
            signal = f"{stars} stars, last push {last_push[:10]}"
        elif e.source_type == "npm":
            signal = f"npm package, updated {str(e.meta.get('date', ''))[:10]}"
        rows.append(
            Competitor(
                evidence_id=e.id, name=e.title, url=e.url,
                what_it_does=(e.snippet or e.page_text)[:160], source_type=e.source_type,
                activity_signal=signal, stars=stars, last_push=last_push,
            )
        )
    return rows[:limit]


Ask = Callable[[str], Awaitable[CuratorOutput]]


async def curate_competitors(competitors: list[Competitor], brief_text: str, ask: Ask) -> list[Competitor]:
    # One small model pass: keep real products (not articles) and rate how much each overlaps the idea.
    # A bad answer must never leave the table empty, so on any problem the rule-based table is kept.
    if not competitors:
        return competitors
    rows = "\n".join(f"{c.evidence_id} | {c.name} | {c.what_it_does}".replace("<", "(").replace(">", ")")
                     for c in competitors)
    context = f"<idea>\n{brief_text.replace('<', '(').replace('>', ')')}\n</idea>\n\n<candidates>\n{rows}\n</candidates>"
    try:
        answer = await ask(context)
    except Exception:
        return competitors
    keep = {i.evidence_id: i for i in answer.items if i.is_product}
    curated = [c.model_copy(update={"overlap": keep[c.evidence_id].overlap}) for c in competitors if c.evidence_id in keep]
    return curated or competitors


async def generate_queries(brief_text: str, ask: Callable[[str], Awaitable], fallback: list[str]) -> list[str]:
    # Model-written search queries, with the rule-based ones as the fallback.
    try:
        answer = await ask(f"<idea>\n{brief_text.replace('<', '(').replace('>', ')')}\n</idea>")
    except Exception:
        return fallback
    queries = [" ".join(q.split())[:90] for q in answer.queries if q.strip()][:5]
    return queries or fallback
