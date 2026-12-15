from collections import Counter
from typing import Optional

from app.schemas.models import Criterion, FinalVerdict, JudgeOutput, NeutralOutput, VoterOutput


def lean_from_bands(criteria: dict[str, Criterion]) -> str:
    # Starting-point thresholds. Tune them on eval/ideas.json and record changes in the README.
    bands = [c.band for c in criteria.values()]
    if criteria["problem_severity"].band == "low" or bands.count("low") >= 3:
        return "dont_proceed"
    if bands.count("high") >= 3 and "low" not in bands:
        return "proceed"
    return "validate_first"


def decide(
    judge: JudgeOutput,
    votes: list[VoterOutput],
    neutral: NeutralOutput,
    voter_providers: Optional[list[str]] = None,
) -> FinalVerdict:
    vote_list = [v.verdict for v in votes]
    top, count = Counter(vote_list).most_common(1)[0]
    agreement = count / len(vote_list)
    if len(vote_list) >= 3 and count == 1:
        top = "validate_first"  # all runs differ: fall back to the cautious middle verdict
    judge_lean = lean_from_bands(judge.criteria)
    signals = {top, judge_lean, neutral.lean}
    disagreement = len(signals) > 1
    if agreement == 1.0 and not disagreement:
        label = "high"
    elif agreement >= 0.67:
        label = "medium"
    else:
        label = "low"
    providers = voter_providers or []
    return FinalVerdict(
        final=top,
        vote_agreement=round(agreement, 2),
        n_votes=len(vote_list),
        votes=vote_list,
        judge_lean=judge_lean,
        neutral_lean=neutral.lean,
        disagreement=disagreement,
        confidence_label=label,
        voter_providers=providers,
        voter_diversity=len(set(providers)) or 1,
    )
