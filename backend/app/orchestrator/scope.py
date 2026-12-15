from app.agents.roles import ROLES
from app.config import get_settings
from app.llm.router import Router
from app.orchestrator.context import build_context
from app.schemas.models import Brief


async def check_scope(brief: Brief, router: Router) -> tuple[bool, str]:
    # Keeps the product honest about its niche. Fails OPEN: if the guard itself errors, the idea runs.
    try:
        ctx = build_context("scope", brief, [], [], [])
        run = await ROLES["scope"].run(router, ctx, max_tokens=get_settings().max_tokens_per_message)
        return run.output.in_scope, run.output.reason
    except Exception:
        return True, ""
