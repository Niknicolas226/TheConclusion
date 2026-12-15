from dataclasses import asdict
from typing import Optional

from app.evaluation.scoreboard import build_scoreboard
from app.evaluation.scoring import rough_score
from app.evaluation.sources import verification_stats
from app.schemas.models import FinalVerdict, JudgeOutput, NeutralOutput, Pivot, TesterOutput, VoterOutput

DISCLAIMER = (
    "This is a structured critique built from public web evidence and language-model reasoning. "
    "It is not a prediction of startup success."
)


def generate_report(
    brief, evidence, competitors, transcript, neutral: NeutralOutput, judge: JudgeOutput,
    votes: list[VoterOutput], test: TesterOutput, verdict: FinalVerdict, models_used: dict, opts,
    *, pivots: Optional[list[Pivot]] = None, usage: Optional[dict] = None, assignment: Optional[dict] = None,
) -> dict:
    stats = verification_stats([t["output"] for t in transcript])
    stats["entailment_checked"] = bool(opts.entailment_check)
    report = {
        "brief": brief.model_dump(),
        "verdict": verdict.model_dump(),
        "rough_score": rough_score(judge.criteria),
        "rough_score_note": "Small secondary indicator. Not a probability of success.",
        "criteria": {k: v.model_dump() for k, v in judge.criteria.items()},
        "strongest_for": judge.strongest_for,
        "strongest_against": judge.strongest_against,
        "unresolved": judge.unresolved,
        "neutral": neutral.model_dump(),
        "votes": [v.model_dump() for v in votes],
        "next_test": test.model_dump(),
        "pivots": [p.model_dump() for p in (pivots or [])],
        "competitors": [c.model_dump() for c in competitors],
        "evidence": [{**e.model_dump(), "page_text": e.page_text[:1500]} for e in evidence],
        "transcript": [
            {"role": t["role"], "round": t["round"], **t["output"].model_dump()} for t in transcript
        ],
        "verification": stats,
        "models_used": models_used,
        "assignment": assignment,  # model names per role; never contains keys
        "usage": usage or {},
        "options": asdict(opts),
        "disclaimer": DISCLAIMER,
    }
    report["scoreboard"] = build_scoreboard(report)
    return report
