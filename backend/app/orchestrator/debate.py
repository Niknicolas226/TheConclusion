import asyncio
import json
import random
from dataclasses import dataclass
from typing import Awaitable, Callable, Optional

from app.agents.base import AgentRun
from app.agents.roles import ROLES
from app.config import get_settings
from app.evaluation.entailment import verify_entailment
from app.evaluation.sources import verify_claims
from app.evaluation.verdict import decide
from app.llm.router import Router
from app.orchestrator.context import build_context
from app.reports.generator import generate_report
from app.research.competitors import build_competitor_table, curate_competitors, generate_queries
from app.research.pipeline import make_queries, research
from app.schemas.models import Brief


@dataclass
class DebateOptions:
    rounds: int = 2
    use_research: bool = True
    quote_check: bool = True
    entailment_check: bool = True  # gate 3: does the quote support the claim? (1 extra call per message)
    n_votes: int = 3
    parallel_votes: bool = True  # independent voters run concurrently; set False on tight rate limits
    smart_queries: bool = True  # model-written search queries + competitor curation (2 extra calls)
    pivots: bool = False  # one extra call that proposes narrower versions of the idea
    shuffle_sides: bool = False


class Cancelled(BaseException):
    # BaseException on purpose: helper steps use "except Exception" to survive model failures, and a
    # user cancel must never be swallowed by them.
    pass


OnMessage = Callable[[str, int, AgentRun], Awaitable[None]]
OnStatus = Callable[[str], Awaitable[None]]
ShouldCancel = Callable[[], Awaitable[bool]]


def summarize_usage(calls: list[dict]) -> dict:
    made = [c for c in calls if c["status"] != "cache_hit"]
    return {
        "calls": len(made),
        "cache_hits": len(calls) - len(made),
        "failures": sum(1 for c in made if c["status"] != "ok"),
        "input_tokens": sum(c["input_tokens"] for c in made),
        "output_tokens": sum(c["output_tokens"] for c in made),
        "latency_ms_total": sum(c["latency_ms"] for c in made),
    }


async def run_pipeline(
    brief: Brief,
    opts: DebateOptions,
    router: Router,
    *,
    on_message: Optional[OnMessage] = None,
    on_status: Optional[OnStatus] = None,
    on_trace: Optional[Callable[[dict], None]] = None,
    should_cancel: Optional[ShouldCancel] = None,
    assignment_summary: Optional[dict] = None,
) -> dict:
    max_tokens = get_settings().max_tokens_per_message
    models_used: dict[str, str] = {}
    calls: list[dict] = []

    def trace(event: dict) -> None:
        calls.append(event)
        if on_trace:
            on_trace(event)

    async def step(role: str, round_no: int, ctx: str, salt: str = "", pin: Optional[int] = None) -> AgentRun:
        if should_cancel and await should_cancel():
            raise Cancelled()
        run = await ROLES[role].run(router, ctx, max_tokens=max_tokens, salt=salt, pin=pin, trace=trace)
        models_used[role] = f"{run.result.provider}/{run.result.model}"
        return run

    def asker(role: str):
        async def ask(ctx: str):
            return (await step(role, 0, ctx)).output

        return ask

    async def emit(role: str, round_no: int, run: AgentRun) -> None:
        if on_message:
            await on_message(role, round_no, run)

    if on_status:
        await on_status("running")

    brief_text = brief.render()
    queries = None
    if opts.use_research and opts.smart_queries:
        queries = await generate_queries(brief_text, asker("queries"), make_queries(brief)["web"])
    evidence = await research(brief, queries) if opts.use_research else []
    competitors = build_competitor_table(evidence)
    if opts.use_research and opts.smart_queries:
        competitors = await curate_competitors(competitors, brief_text, asker("curator"))

    transcript: list[dict] = []
    order = ["supporter", "opposer"]
    if opts.shuffle_sides and random.random() < 0.5:
        order.reverse()
    for round_no in range(1, opts.rounds + 1):
        for role in order:
            ctx = build_context(role, brief, evidence, competitors, transcript, round_no, opts.rounds)
            run = await step(role, round_no, ctx)
            run.output = verify_claims(run.output, evidence, opts.quote_check)
            if opts.entailment_check:
                run.output = await verify_entailment(run.output, asker("entailment"))
            transcript.append({"role": role, "round": round_no, "output": run.output})
            await emit(role, round_no, run)

    if on_status:
        await on_status("evaluating")
    base = (brief, evidence, competitors, transcript)

    neutral_run = await step("neutral", 0, build_context("neutral", *base))
    await emit("neutral", 0, neutral_run)

    judge_ctx = build_context("judge", *base, extra={"neutral_analysis": neutral_run.output.model_dump_json()})
    judge_run = await step("judge", 0, judge_ctx)
    await emit("judge", 0, judge_run)

    # Voters never see the judge or neutral output. Voter i starts on provider i of the voter chain, so a
    # mixed assignment (for example Claude, GPT and Gemini) gives genuinely independent votes.
    voter_ctx = build_context("voter", *base)
    if opts.parallel_votes:
        vote_runs = list(
            await asyncio.gather(*[step("voter", 0, voter_ctx, salt=f"vote{i}", pin=i) for i in range(opts.n_votes)])
        )
    else:
        vote_runs = [await step("voter", 0, voter_ctx, salt=f"vote{i}", pin=i) for i in range(opts.n_votes)]
    for vote_run in vote_runs:
        await emit("voter", 0, vote_run)
    votes = [r.output for r in vote_runs]
    voter_labels = sorted({f"{r.result.provider}/{r.result.model}" for r in vote_runs})
    models_used["voter"] = ", ".join(voter_labels)

    tester_ctx = build_context(
        "tester",
        *base,
        extra={
            "judge_unresolved": json.dumps(judge_run.output.unresolved),
            "neutral_missing_evidence": json.dumps(neutral_run.output.missing_evidence),
        },
    )
    tester_run = await step("tester", 0, tester_ctx)
    await emit("tester", 0, tester_run)

    pivots = []
    if opts.pivots:
        pivot_ctx = build_context(
            "pivot",
            *base,
            extra={
                "strongest_against": judge_run.output.strongest_against,
                "judge_unresolved": json.dumps(judge_run.output.unresolved),
            },
        )
        pivot_run = await step("pivot", 0, pivot_ctx)
        await emit("pivot", 0, pivot_run)
        pivots = pivot_run.output.pivots

    verdict = decide(
        judge_run.output, votes, neutral_run.output, voter_providers=[r.result.provider for r in vote_runs]
    )
    return generate_report(
        brief, evidence, competitors, transcript, neutral_run.output, judge_run.output,
        votes, tester_run.output, verdict, models_used, opts,
        pivots=pivots, usage=summarize_usage(calls), assignment=assignment_summary,
    )
