import asyncio
from typing import Optional

from app.config import get_settings
from app.db import repo
from app.db.session import SessionLocal
from app.deps import get_router
from app.llm.registry import ModelRef, build_session_router
from app.llm.router import Router
from app.llm.secrets import redact
from app.orchestrator.debate import Cancelled, DebateOptions, run_pipeline
from app.orchestrator.events import bus
from app.orchestrator.keystore import keystore
from app.orchestrator.scope import check_scope
from app.schemas.models import Brief

_slots = asyncio.Semaphore(get_settings().max_concurrent_debates)


def router_for(secret: Optional[dict]) -> Router:
    # Bring-your-own-key debates get a router of their own; everyone else shares the server router.
    if secret:
        return build_session_router(get_settings(), secret["assignment"], secret["keys"])
    return get_router()


def options_from(stored: dict, rounds: int, voter_models: int = 1) -> DebateOptions:
    s = get_settings()
    # A voter list of 2 or more models means "one independent vote per model".
    return DebateOptions(
        rounds=rounds, n_votes=voter_models if voter_models > 1 else s.n_votes, parallel_votes=stored.get("parallel_votes", s.parallel_votes),
        entailment_check=s.entailment_check, smart_queries=s.smart_queries, pivots=bool(stored.get("pivots", False)),
    )


def assignment_to_refs(raw: dict) -> dict[str, list[ModelRef]]:
    return {role: [ModelRef(**r) for r in refs] for role, refs in raw.items()}


async def run_session(session_id: str) -> None:
    # Runs as a FastAPI background task. Everything is persisted as it happens.
    settings = get_settings()
    secret = keystore.take(session_id)  # taken once: the keys are gone from memory when this run ends
    try:
        async with _slots:
            await _run(session_id, secret, settings)
    finally:
        bus.close(session_id)


async def _run(session_id: str, secret: Optional[dict], settings) -> None:
    with SessionLocal() as db:
        session = repo.get_session(db, session_id)
        if session is None or session.status == "cancelled":
            return
        brief = Brief(**session.brief_json)
        summary = session.assignment_json
        wants_keys = summary is not None
        stored_options, rounds = session.options_json or {}, session.rounds
    secrets = list(secret["keys"].values()) if secret else []
    voters = len(secret["assignment"]["voter"]) if secret else 1
    opts = options_from(stored_options, rounds, voters)

    def fail(message: str, status: str = "failed") -> None:
        with SessionLocal() as db:
            repo.set_status(db, session_id, status, redact(message, secrets)[:500])
        bus.publish(session_id, {"type": "status", "status": status})

    if wants_keys and secret is None:
        return fail("your API keys expired before the debate started; submit it again")

    async def should_cancel() -> bool:
        with SessionLocal() as db:
            s = repo.get_session(db, session_id)
            return s is None or s.status == "cancelled"

    async def on_status(status: str) -> None:
        with SessionLocal() as db:
            repo.set_status(db, session_id, status)
        bus.publish(session_id, {"type": "status", "status": status})

    async def on_message(role: str, round_no: int, run) -> None:
        with SessionLocal() as db:
            repo.save_message(db, session_id, role, round_no, run)
        bus.publish(session_id, {"type": "message", "role": role, "round": round_no})

    def on_trace(call: dict) -> None:
        with SessionLocal() as db:
            repo.save_call(db, session_id, call)

    try:
        router = router_for(secret)
        in_scope, reason = await check_scope(brief, router)
        if not in_scope:
            return fail(reason or "this tool evaluates software ideas only", "out_of_scope")
        report = await asyncio.wait_for(
            run_pipeline(
                brief, opts, router, on_message=on_message, on_status=on_status, on_trace=on_trace,
                should_cancel=should_cancel, assignment_summary=summary,
            ),
            timeout=settings.debate_timeout_s,
        )
        with SessionLocal() as db:
            repo.save_report(db, session_id, report)
            repo.set_status(db, session_id, "completed")
        bus.publish(session_id, {"type": "status", "status": "completed"})
    except Cancelled:
        bus.publish(session_id, {"type": "status", "status": "cancelled"})  # status is already "cancelled"
    except asyncio.TimeoutError:
        fail("debate timed out")
    except Exception as exc:  # never fabricate output: record the failure, with keys redacted
        fail(str(exc))
