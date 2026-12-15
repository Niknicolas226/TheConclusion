from app.agents.roles import ROLES
from app.config import get_settings
from app.llm.router import Router
from app.orchestrator.context import build_context
from app.schemas.models import Brief


async def ask_clarifier(brief: Brief, router: Router) -> list[str]:
    ctx = build_context("clarifier", brief, [], [], [])
    run = await ROLES["clarifier"].run(router, ctx, max_tokens=get_settings().max_tokens_per_message)
    return [q.strip() for q in run.output.questions if q.strip()][:3]
