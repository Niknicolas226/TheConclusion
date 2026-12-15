import hashlib
import uuid
from datetime import timedelta
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.base import AgentRun
from app.api.access import hash_token
from app.db.models import (
    AgentMessage, DebateSession, Feedback, Idea, LLMCall, Report, ShareLink, TestResult, utcnow,
)
from app.schemas.models import Brief

ACTIVE = ("queued", "running", "evaluating", "needs_clarification")


def new_id() -> str:
    return uuid.uuid4().hex[:16]


def idea_hash(brief: Brief) -> str:
    return hashlib.sha256(f"{brief.title}|{brief.description}".lower().encode()).hexdigest()[:32]


def create_session(
    db: Session, brief: Brief, rounds: int, status: str, ip_hash: str, *,
    access_token: str, assignment: Optional[dict] = None, options: Optional[dict] = None,
    parent_session_id: Optional[str] = None,
) -> DebateSession:
    idea = Idea(
        id=new_id(), title=brief.title, description=brief.description,
        target_users=brief.target_users, problem=brief.problem, idea_hash=idea_hash(brief),
    )
    session = DebateSession(
        id=new_id(), idea_id=idea.id, brief_json=brief.model_dump(), rounds=rounds, status=status,
        ip_hash=ip_hash, access_hash=hash_token(access_token), assignment_json=assignment,
        options_json=options or {}, parent_session_id=parent_session_id,
    )
    db.add_all([idea, session])
    db.commit()
    return session


def get_session(db: Session, session_id: str) -> Optional[DebateSession]:
    return db.get(DebateSession, session_id)


def set_status(db: Session, session_id: str, status: str, error: Optional[str] = None) -> None:
    session = db.get(DebateSession, session_id)
    if session is None:
        return
    session.status = status
    if error is not None:
        session.error = error
    db.commit()


def save_message(db: Session, session_id: str, role: str, round_no: int, run: AgentRun) -> None:
    db.add(
        AgentMessage(
            session_id=session_id, role=role, round=round_no, provider=run.result.provider,
            model=run.result.model, prompt_hash=run.prompt_hash, content_json=run.output.model_dump(),
            input_tokens=run.result.input_tokens, output_tokens=run.result.output_tokens,
        )
    )
    db.commit()


def save_call(db: Session, session_id: str, call: dict) -> None:
    db.add(LLMCall(session_id=session_id, **{**call, "cache_hit": int(call.get("cache_hit", False))}))
    db.commit()


def save_report(db: Session, session_id: str, report: dict) -> None:
    db.add(
        Report(
            session_id=session_id, verdict=report["verdict"]["final"], score=report["rough_score"],
            report_json=report,
        )
    )
    session = db.get(DebateSession, session_id)
    if session is not None:
        session.models_used = report["models_used"]
    db.commit()


def list_messages(db: Session, session_id: str) -> list[AgentMessage]:
    stmt = select(AgentMessage).where(AgentMessage.session_id == session_id).order_by(AgentMessage.id)
    return list(db.scalars(stmt))


def get_report(db: Session, session_id: str) -> Optional[Report]:
    return db.scalars(select(Report).where(Report.session_id == session_id)).first()


def find_recent_duplicate(db: Session, brief: Brief, ip_hash: str, minutes: int = 10) -> Optional[DebateSession]:
    # Only the SAME client is matched. Otherwise a duplicate would hand one person's session id
    # (and so access to it) to a stranger who typed the same idea.
    since = utcnow() - timedelta(minutes=minutes)
    stmt = (
        select(DebateSession)
        .join(Idea, Idea.id == DebateSession.idea_id)
        .where(Idea.idea_hash == idea_hash(brief), DebateSession.created_at >= since)
        .where(DebateSession.ip_hash == ip_hash, DebateSession.status.in_(ACTIVE))
    )
    return db.scalars(stmt).first()


def count_today_for_ip(db: Session, ip_hash: str) -> int:
    since = utcnow() - timedelta(hours=24)
    stmt = select(func.count()).select_from(DebateSession).where(
        DebateSession.ip_hash == ip_hash, DebateSession.created_at >= since
    )
    return int(db.scalar(stmt) or 0)


def fail_orphans(db: Session) -> None:
    # After a restart, debates that were mid-flight can never finish. Mark them failed honestly.
    for session in db.scalars(select(DebateSession).where(DebateSession.status.in_(("queued", "running", "evaluating")))):
        session.status = "failed"
        session.error = "server restarted before the debate finished"
    db.commit()


# ---- follow-up loop -----------------------------------------------------------------------------
def add_test_result(db: Session, session_id: str, text: str, outcome: str) -> TestResult:
    row = TestResult(session_id=session_id, result_text=text, outcome=outcome)
    db.add(row)
    db.commit()
    return row


def list_test_results(db: Session, session_id: str) -> list[TestResult]:
    stmt = select(TestResult).where(TestResult.session_id == session_id).order_by(TestResult.id)
    return list(db.scalars(stmt))


# ---- share links --------------------------------------------------------------------------------
def create_share(db: Session, session_id: str, token: str) -> ShareLink:
    link = ShareLink(session_id=session_id, token=token)
    db.add(link)
    db.commit()
    return link


def get_share(db: Session, token: str) -> Optional[ShareLink]:
    link = db.scalars(select(ShareLink).where(ShareLink.token == token)).first()
    return link if link and link.revoked_at is None else None


def revoke_shares(db: Session, session_id: str) -> int:
    n = 0
    for link in db.scalars(select(ShareLink).where(ShareLink.session_id == session_id, ShareLink.revoked_at.is_(None))):
        link.revoked_at = utcnow()
        n += 1
    db.commit()
    return n


# ---- feedback -----------------------------------------------------------------------------------
def add_feedback(
    db: Session, session_id: str, useful: bool, changed_decision: Optional[bool],
    found_new_competitor: Optional[bool], comment: str,
) -> Feedback:
    row = Feedback(
        session_id=session_id, useful=int(useful),
        changed_decision=None if changed_decision is None else int(changed_decision),
        found_new_competitor=None if found_new_competitor is None else int(found_new_competitor),
        comment=comment[:1000],
    )
    db.add(row)
    db.commit()
    return row


def feedback_summary(db: Session) -> dict:
    rows = list(db.scalars(select(Feedback)))
    n = len(rows)

    def pct(values: list[int]) -> Optional[int]:
        return round(100 * sum(values) / len(values)) if values else None

    return {
        "responses": n,
        "useful_pct": pct([r.useful for r in rows]),
        "changed_decision_pct": pct([r.changed_decision for r in rows if r.changed_decision is not None]),
        "found_new_competitor_pct": pct([r.found_new_competitor for r in rows if r.found_new_competitor is not None]),
    }


def ops_summary(db: Session) -> dict:
    # Powers the admin page: failure rate, cache hits, tokens, per provider.
    calls = list(db.scalars(select(LLMCall)))
    by_provider: dict[str, dict] = {}
    for c in calls:
        p = by_provider.setdefault(c.provider, {"calls": 0, "failures": 0, "cache_hits": 0, "tokens": 0})
        p["calls"] += 1
        p["failures"] += int(c.status not in ("ok", "cache_hit"))
        p["cache_hits"] += c.cache_hit
        p["tokens"] += c.input_tokens + c.output_tokens
    statuses = dict(db.execute(select(DebateSession.status, func.count()).group_by(DebateSession.status)).all())
    return {"debates_by_status": statuses, "providers": by_provider, "calls": len(calls)}
