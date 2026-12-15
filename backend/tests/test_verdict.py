from app.evaluation.verdict import decide, lean_from_bands
from app.schemas.models import Criterion, JudgeOutput, NeutralOutput, VoterOutput

KEYS = ["problem_severity", "existing_alternatives", "build_effort", "adoption_path", "sustainability"]


def crit(*bands):
    return {k: Criterion(band=b, reason="r") for k, b in zip(KEYS, bands)}


def judge(*bands):
    return JudgeOutput(criteria=crit(*bands))
def vote(v):
    return VoterOutput(verdict=v, reasons=["r"])


def neutral(lean):
    return NeutralOutput(facts=[], assumptions=[], missing_evidence=[], lean=lean)


def test_low_problem_severity_means_dont_proceed():
    assert lean_from_bands(crit("low", "high", "high", "high", "high")) == "dont_proceed"


def test_three_highs_no_lows_means_proceed():
    assert lean_from_bands(crit("high", "high", "high", "medium", "medium")) == "proceed"
def test_full_agreement_is_high_confidence():
    v = decide(judge("medium", "medium", "medium", "medium", "medium"),
               [vote("validate_first")] * 3, neutral("validate_first"))
    assert v.final == "validate_first" and v.vote_agreement == 1.0
    assert v.disagreement is False and v.confidence_label == "high"


def test_split_votes_flag_disagreement():
    v = decide(judge("high", "high", "high", "medium", "medium"),
               [vote("proceed"), vote("validate_first"), vote("validate_first")], neutral("validate_first"))
    assert v.final == "validate_first"
    assert v.vote_agreement == 0.67
    assert v.disagreement is True


def test_all_different_votes_fall_back_to_validate_first():
    v = decide(judge("medium", "medium", "medium", "medium", "medium"),
               [vote("proceed"), vote("validate_first"), vote("dont_proceed")], neutral("validate_first"))
    assert v.final == "validate_first" and v.confidence_label == "low"


def test_voter_diversity_counts_distinct_providers():
    v = decide(judge("medium", "medium", "medium", "medium", "medium"),
               [vote("validate_first")] * 3, neutral("validate_first"),
               voter_providers=["openai", "anthropic", "gemini"])
    assert v.voter_diversity == 3 and v.voter_providers == ["openai", "anthropic", "gemini"]
    v = decide(judge("medium", "medium", "medium", "medium", "medium"),
               [vote("validate_first")] * 3, neutral("validate_first"))
    assert v.voter_diversity == 1
