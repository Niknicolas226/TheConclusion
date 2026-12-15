import asyncio
import hmac
import json
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.access import client_ip, ip_hash, new_token, token_matches
from app.config import get_settings
from app.db import repo
from app.db.session import get_db
from app.evaluation.scoreboard import aggregate
from app.llm.registry import parse_assignment, summarize
from app.orchestrator.clarify import ask_clarifier
from app.orchestrator.events import END, bus
from app.orchestrator.keystore import keystore
from app.orchestrator.runner import router_for, run_session
from app.reports.diff import diff_reports
from app.reports.markdown import to_markdown
from app.schemas.models import Brief, ProjectType

router = APIRouter(prefix="/api/v1")


class IdeaIn(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=20, max_length=2000)
    target_users: str = Field(default="", max_length=300)
    problem: str = Field(default="", max_length=600)
    project_type: ProjectType = "other_software"
    rounds: int = Field(default=2, ge=1, le=3)
    clarify: bool = False
    pivots: bool = False
    parallel_votes: bool = True
    # Bring your own models. Both fields are optional; without them the server's own models are used.
    # models: {"supporter": {"provider": "openai", "model": "..."}, "voter": [{...}, {...}], ...}
    # keys:   {"openai": "sk-...", "anthropic": "sk-ant-..."}  (held in memory only, never stored)
    models: Optional[dict] = None
    keys: Optional[dict] = None


class ClarifyIn(BaseModel):
    answers: list[str] = Field(min_length=1, max_length=3)


class FollowUpIn(BaseModel):
    result_text: str = Field(min_length=10, max_length=2000)
    outcome: str = Field(pattern="^(pass|fail|inconclusive)$")
    models: Optional[dict] = None
    keys: Optional[dict] = None


class FeedbackIn(BaseModel):
    useful: bool
    changed_decision: Optional[bool] = None
    found_new_competitor: Optional[bool] = None
    comment: str = Field(default="", max_length=1000)


class DashboardItem(BaseModel):
    id: str
    token: str


class DashboardIn(BaseModel):
    debates: list[DashboardItem] = Field(max_length=200)


def _client(request: Request) -> str:
    peer = request.client.host if request.client else "unknown"
    return ip_hash(client_ip(request.headers, peer, get_settings().trusted_proxy_hops))


def _check_invite(code: Optional[str]) -> None:
    expected = get_settings().invite_code
    if expected and not hmac.compare_digest((code or "").encode(), expected.encode()):
        raise HTTPException(403, "an invite code is required")


def _authorize(db: Session, session_id: str, token: Optional[str]):
    # 404 for both "no such debate" and "wrong token", so ids cannot be probed.
    session = repo.get_session(db, session_id)
    if session is None or not token_matches(token, session.access_hash):
        raise HTTPException(404, "debate not found")
    return session


def _byok(models: Optional[dict], keys: Optional[dict]):
    # Returns (assignment_refs, summary, keys) or (None, None, None) when the server's models are used.
    if models is None and keys is None:
        return None, None, None
    settings = get_settings()
    if not settings.allow_user_keys:
        raise HTTPException(403, "bringing your own keys is disabled on this server")
    if not models or not keys:
        raise HTTPException(422, "send both models and keys, or neither")
    try:
        refs = parse_assignment(models, keys)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    stored = {role: [{"provider": r.provider, "model": r.model} for r in rs] for role, rs in refs.items()}
    return refs, {**summarize(refs), "stored": stored, "own_keys": True}, keys


def _stash(session_id: str, refs, keys) -> None:
    if refs is not None:
        keystore.put(session_id, {"assignment": refs, "keys": dict(keys)})


@router.get("/health")
def health():
    s = get_settings()
    return {"ok": True, "mock_mode": s.mock_mode, "user_keys": s.allow_user_keys, "invite_required": bool(s.invite_code)}


@router.post("/debates", status_code=202)
async def create_debate(
    payload: IdeaIn, background: BackgroundTasks, request: Request, db: Session = Depends(get_db),
    x_invite_code: Optional[str] = Header(default=None),
):
    settings = get_settings()
    _check_invite(x_invite_code)
    refs, summary, keys = _byok(payload.models, payload.keys)
    brief = Brief(
        title=payload.title.strip(), description=payload.description.strip(),
        target_users=payload.target_users.strip(), problem=payload.problem.strip(),
        project_type=payload.project_type,
    )
    who = _client(request)
    duplicate = repo.find_recent_duplicate(db, brief, who)
    if duplicate:  # same client, same idea, still running: reuse it (they already hold its token)
        return {"id": duplicate.id, "status": duplicate.status, "duplicate": True}

    limit = settings.debates_per_ip_per_day * (settings.byok_limit_multiplier if refs else 1)
    if repo.count_today_for_ip(db, who) >= limit:
        raise HTTPException(429, "daily debate limit reached for this client")

    rounds = min(payload.rounds, settings.max_rounds)
    options = {"pivots": payload.pivots, "parallel_votes": payload.parallel_votes}
    token = new_token()  # shown once; only its hash is stored

    if payload.clarify:
        try:
            questions = await ask_clarifier(brief, router_for({"assignment": refs, "keys": keys} if refs else None))
        except Exception:
            questions = []
        if questions:
            session = repo.create_session(
                db, brief, rounds, "needs_clarification", who, access_token=token,
                assignment=summary, options=options,
            )
            session.questions_json = questions
            db.commit()
            _stash(session.id, refs, keys)
            return {"id": session.id, "status": session.status, "questions": questions, "access_token": token}

    session = repo.create_session(
        db, brief, rounds, "queued", who, access_token=token, assignment=summary, options=options
    )
    _stash(session.id, refs, keys)
    background.add_task(run_session, session.id)
    return {"id": session.id, "status": session.status, "access_token": token}


@router.post("/debates/{session_id}/clarify", status_code=202)
def answer_clarification(
    session_id: str, payload: ClarifyIn, background: BackgroundTasks, db: Session = Depends(get_db),
    x_debate_token: Optional[str] = Header(default=None),
):
    session = _authorize(db, session_id, x_debate_token)
    if session.status != "needs_clarification":
        raise HTTPException(409, "this debate is not waiting for clarification")
    brief = Brief(**session.brief_json)
    questions = session.questions_json or []
    brief.clarifications = [{"q": q, "a": a.strip()} for q, a in zip(questions, payload.answers) if a.strip()]
    session.brief_json = brief.model_dump()
    session.status = "queued"
    db.commit()
    background.add_task(run_session, session.id)
    return {"id": session.id, "status": session.status}


@router.get("/debates/{session_id}")
def get_debate(session_id: str, db: Session = Depends(get_db), x_debate_token: Optional[str] = Header(default=None)):
    session = _authorize(db, session_id, x_debate_token)
    messages = repo.list_messages(db, session_id)
    step = {"role": messages[-1].role, "round": messages[-1].round} if messages else None
    return {
        "id": session.id, "status": session.status, "error": session.error, "rounds": session.rounds,
        "step": step, "message_count": len(messages), "questions": session.questions_json or [],
        "parent_session_id": session.parent_session_id, "assignment": session.assignment_json,
        "created_at": session.created_at.isoformat(),
    }


@router.get("/debates/{session_id}/messages")
def get_messages(session_id: str, db: Session = Depends(get_db), x_debate_token: Optional[str] = Header(default=None)):
    _authorize(db, session_id, x_debate_token)
    return [
        {
            "id": m.id, "role": m.role, "round": m.round, "provider": m.provider, "model": m.model,
            "content": m.content_json, "input_tokens": m.input_tokens, "output_tokens": m.output_tokens,
        }
        for m in repo.list_messages(db, session_id)
    ]


def _sse(event: dict) -> str:
    return f"data: {json.dumps(event)}\n\n"


@router.get("/debates/{session_id}/events")
async def stream_events(session_id: str, token: str = Query(default=""), db: Session = Depends(get_db)):
    # Server-sent events. EventSource cannot set headers, so the token travels in the query string here
    # (use short-lived tokens or a cookie if your logs capture URLs). The frontend falls back to polling.
    session = _authorize(db, session_id, token)
    status = session.status
    done = status not in repo.ACTIVE

    async def gen():
        yield _sse({"type": "status", "status": status})
        if done:
            yield _sse(END)
            return
        events = bus.subscribe(session_id)
        try:
            while True:
                try:
                    event = await asyncio.wait_for(events.__anext__(), timeout=15)
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
                    continue
                except StopAsyncIteration:
                    return
                yield _sse(event)
                if event is END:
                    return
        finally:
            await events.aclose()

    return StreamingResponse(
        gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )


@router.get("/debates/{session_id}/report")
def get_report(session_id: str, db: Session = Depends(get_db), x_debate_token: Optional[str] = Header(default=None)):
    session = _authorize(db, session_id, x_debate_token)
    report = repo.get_report(db, session_id)
    if report is None:
        raise HTTPException(404, f"report not ready (status: {session.status})")
    return report.report_json


@router.get("/debates/{session_id}/report.md", response_class=PlainTextResponse)
def get_report_markdown(
    session_id: str, db: Session = Depends(get_db), x_debate_token: Optional[str] = Header(default=None),
    token: str = Query(default=""),
):
    _authorize(db, session_id, x_debate_token or token)  # query token lets a plain link download the file
    report = repo.get_report(db, session_id)
    if report is None:
        raise HTTPException(404, "report not ready")
    return to_markdown(report.report_json)


@router.post("/debates/{session_id}/cancel")
def cancel_debate(session_id: str, db: Session = Depends(get_db), x_debate_token: Optional[str] = Header(default=None)):
    session = _authorize(db, session_id, x_debate_token)
    if session.status in repo.ACTIVE:
        repo.set_status(db, session_id, "cancelled")
        keystore.drop(session_id)
    return {"id": session_id, "status": repo.get_session(db, session_id).status}


# ---- follow-up loop: report what happened, get an updated verdict --------------------------------
@router.post("/debates/{session_id}/followup", status_code=202)
def follow_up(
    session_id: str, payload: FollowUpIn, background: BackgroundTasks, request: Request,
    db: Session = Depends(get_db), x_debate_token: Optional[str] = Header(default=None),
    x_invite_code: Optional[str] = Header(default=None),
):
    _check_invite(x_invite_code)
    parent = _authorize(db, session_id, x_debate_token)
    report = repo.get_report(db, session_id)
    if report is None:
        raise HTTPException(409, "the first debate has not finished yet")
    repo.add_test_result(db, session_id, payload.result_text, payload.outcome)
    refs, summary, keys = _byok(payload.models, payload.keys)
    if refs is None and parent.assignment_json:
        raise HTTPException(422, "the first debate used your own keys; send models and keys again")
    brief = Brief(**parent.brief_json)
    test = report.report_json["next_test"]["test"]
    brief.clarifications = list(brief.clarifications) + [
        {"q": f"Result of the suggested test ({test}): {payload.outcome}", "a": payload.result_text.strip()}
    ]
    who = _client(request)
    token = new_token()
    session = repo.create_session(
        db, brief, parent.rounds, "queued", who, access_token=token, assignment=summary,
        options=parent.options_json or {}, parent_session_id=parent.id,
    )
    _stash(session.id, refs, keys)
    background.add_task(run_session, session.id)
    return {"id": session.id, "status": session.status, "access_token": token, "parent": parent.id}


@router.get("/debates/{session_id}/diff")
def get_diff(session_id: str, db: Session = Depends(get_db), x_debate_token: Optional[str] = Header(default=None)):
    session = _authorize(db, session_id, x_debate_token)
    if not session.parent_session_id:
        raise HTTPException(404, "this debate is not a follow-up")
    new, old = repo.get_report(db, session_id), repo.get_report(db, session.parent_session_id)
    if new is None or old is None:
        raise HTTPException(404, "both reports must be finished")
    return diff_reports(old.report_json, new.report_json)


# ---- share links ----------------------------------------------------------------------------------
@router.post("/debates/{session_id}/share")
def create_share(session_id: str, db: Session = Depends(get_db), x_debate_token: Optional[str] = Header(default=None)):
    _authorize(db, session_id, x_debate_token)
    if repo.get_report(db, session_id) is None:
        raise HTTPException(409, "report not ready")
    token = new_token()
    repo.create_share(db, session_id, token)
    return {"share_token": token, "path": f"/shared/{token}"}


@router.delete("/debates/{session_id}/share")
def revoke_share(session_id: str, db: Session = Depends(get_db), x_debate_token: Optional[str] = Header(default=None)):
    _authorize(db, session_id, x_debate_token)
    return {"revoked": repo.revoke_shares(db, session_id)}


@router.get("/shared/{share_token}")
def get_shared(share_token: str, db: Session = Depends(get_db)):
    link = repo.get_share(db, share_token)
    report = repo.get_report(db, link.session_id) if link else None
    if report is None:
        raise HTTPException(404, "shared report not found")
    return report.report_json


# ---- feedback, dashboard, ops ---------------------------------------------------------------------
@router.post("/debates/{session_id}/feedback", status_code=201)
def post_feedback(
    session_id: str, payload: FeedbackIn, db: Session = Depends(get_db),
    x_debate_token: Optional[str] = Header(default=None),
):
    _authorize(db, session_id, x_debate_token)
    repo.add_feedback(db, session_id, payload.useful, payload.changed_decision, payload.found_new_competitor, payload.comment)
    return {"ok": True}


@router.post("/dashboard")
def dashboard(payload: DashboardIn, db: Session = Depends(get_db)):
    # The browser keeps its own (id, token) pairs. Only debates whose token matches are counted.
    items = []
    for d in payload.debates:
        session = repo.get_session(db, d.id)
        report = repo.get_report(db, d.id) if session and token_matches(d.token, session.access_hash) else None
        if report is not None:
            items.append({"verdict": report.verdict, "scoreboard": report.report_json["scoreboard"]})
    return aggregate(items)


@router.get("/admin/ops")
def ops(db: Session = Depends(get_db), x_admin_token: Optional[str] = Header(default=None)):
    expected = get_settings().admin_token
    if not expected:
        raise HTTPException(404, "not found")
    if not hmac.compare_digest((x_admin_token or "").encode(), expected.encode()):
        raise HTTPException(403, "forbidden")
    return {**repo.ops_summary(db), "feedback": repo.feedback_summary(db)}
