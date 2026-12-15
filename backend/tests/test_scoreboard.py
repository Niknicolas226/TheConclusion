import copy
from datetime import datetime, timezone

from app.evaluation.scoreboard import aggregate, build_scoreboard

NOW = datetime(2026, 10, 16, tzinfo=timezone.utc)
KEYS = ["problem_severity", "existing_alternatives", "build_effort", "adoption_path", "sustainability"]


def make_report():
    return {
        "verification": {
            "total": 10, "verified": 4, "assumption": 3, "downgraded_unknown_url": 2,
            "downgraded_quote_not_found": 1, "downgraded_not_supported": 0, "entailment_checked": True,
        },
        "criteria": {k: {"band": "medium", "reason": f"reason {k}"} for k in KEYS},
        "verdict": {
            "final": "validate_first", "vote_agreement": 0.67, "n_votes": 3,
            "votes": ["validate_first", "validate_first", "proceed"],
            "judge_lean": "validate_first", "neutral_lean": "validate_first", "disagreement": True,
        },
        "competitors": [
            {"evidence_id": "E1", "name": "big/active", "stars": 5000, "last_push": "2026-09-20T00:00:00Z"},
            {"evidence_id": "E2", "name": "old/popular", "stars": 300, "last_push": "2024-01-01T00:00:00Z"},
            {"evidence_id": "E3", "name": "tiny/new", "stars": 10, "last_push": "2026-10-01T00:00:00Z"},
        ],
        "evidence": [
            {"id": "E1", "source_type": "github", "page_text": "readme"},
            {"id": "E2", "source_type": "github", "page_text": ""},
            {"id": "E3", "source_type": "web", "page_text": "text"},
            {"id": "E4", "source_type": "web", "page_text": ""},
        ],
        "transcript": [
            {"role": "supporter", "round": 1, "claims": [
                {"id": "c1", "verified": True}, {"id": "c2", "verified": True},
                {"id": "c3", "verified": False, "downgrade_reason": "unknown_url"},
                {"id": "c4", "verified": False, "downgrade_reason": None}]},
            {"role": "opposer", "round": 1, "claims": [
                {"id": "c1", "verified": True}, {"id": "c2", "verified": False, "downgrade_reason": None}]},
        ],
        "next_test": {"test": "Post to Show HN", "pass_signal": "5 of 30 ask", "fail_signal": "fewer than 2 of 30"},
        "models_used": {"supporter": "groq/m", "judge": "gemini/g", "voter": "gemini/g, openai/o"},
        "unresolved": ["x"],
        "strongest_for": "a",
        "strongest_against": "b",
    }


def ids(flags):
    return [f["id"] for f in flags]


def test_big_active_competitor_is_a_red_flag():
    sb = build_scoreboard(make_report(), NOW)
    assert "big_active_competitor" in ids(sb["red_flags"])
    flag = next(f for f in sb["red_flags"] if f["id"] == "big_active_competitor")
    assert flag["evidence_ids"] == ["E1"] and "5000 stars" in flag["reason"]


def test_abandoned_popular_alternative_is_a_green_flag():
    sb = build_scoreboard(make_report(), NOW)
    assert "abandoned_alternatives" in ids(sb["green_flags"])
    assert sb["counts"]["competitors_abandoned"] == 1 and sb["counts"]["competitors_active"] == 2


def test_counts_come_from_the_report():
    sb = build_scoreboard(make_report(), NOW)
    c = sb["counts"]
    assert (c["claims_total"], c["verified"], c["dropped"]) == (10, 4, 3)
    assert c["sources"] == {"github": 2, "web": 2}
    assert c["votes"] == {"validate_first": 2, "proceed": 1}
    assert sb["pros"]["for_idea"] == {"verified": 2, "rejected": 1, "assumption": 1}
    assert sb["cons"]["against_idea"] == {"verified": 1, "assumption": 1}
    assert c["red_flags"] == len(sb["red_flags"]) and c["green_flags"] == len(sb["green_flags"])


def test_low_and_high_criteria_become_flags():
    r = make_report()
    r["criteria"]["problem_severity"]["band"] = "low"
    r["criteria"]["build_effort"]["band"] = "high"
    sb = build_scoreboard(r, NOW)
    assert "low_problem_severity" in ids(sb["red_flags"])
    assert "high_build_effort" in ids(sb["green_flags"])


def test_dropped_share_flag_needs_enough_rejections():
    sb = build_scoreboard(make_report(), NOW)  # 3 dropped of 7 sourced = 43 percent
    assert "many_sources_rejected" in ids(sb["red_flags"])
    r = make_report()
    r["verification"].update(downgraded_unknown_url=1, downgraded_quote_not_found=0)  # only 1 dropped
    assert "many_sources_rejected" not in ids(build_scoreboard(r, NOW)["red_flags"])


def test_thin_evidence_and_no_verified_claims():
    r = make_report()
    r["evidence"] = r["evidence"][:2]
    r["verification"]["verified"] = 0
    sb = build_scoreboard(r, NOW)
    assert "thin_evidence" in ids(sb["red_flags"]) and "no_verified_claims" in ids(sb["red_flags"])


def test_disagreement_and_unanimity_are_opposites():
    sb = build_scoreboard(make_report(), NOW)
    assert "signals_disagree" in ids(sb["red_flags"]) and "unanimous_votes" not in ids(sb["green_flags"])
    r = make_report()
    r["verdict"].update(disagreement=False, vote_agreement=1.0, votes=["validate_first"] * 3)
    sb = build_scoreboard(r, NOW)
    assert "unanimous_votes" in ids(sb["green_flags"]) and "signals_disagree" not in ids(sb["red_flags"])


def test_limitations_are_computed():
    sb = build_scoreboard(make_report(), NOW)
    text = " ".join(sb["limitations"])
    assert "1 of 2 web sources had no readable page text" in text
    assert "Pricing and willingness to pay were not measured." in text
    assert "one provider" not in text  # groq + gemini + openai
    r = make_report()
    r["models_used"] = {"supporter": "groq/m", "judge": "groq/m"}
    r["verification"]["entailment_checked"] = False
    text = " ".join(build_scoreboard(r, NOW)["limitations"])
    assert "one provider (groq)" in text and "not to support the claim" in text


def test_testable_flag_needs_numbers_on_both_signals():
    assert "testable" in ids(build_scoreboard(make_report(), NOW)["green_flags"])
    r = make_report()
    r["next_test"]["fail_signal"] = "nobody replies"
    assert "testable" not in ids(build_scoreboard(r, NOW)["green_flags"])


def test_scoreboard_does_not_mutate_the_report():
    r = make_report()
    before = copy.deepcopy(r)
    build_scoreboard(r, NOW)
    assert r == before


def test_aggregate_across_ideas():
    a = {"verdict": "validate_first", "scoreboard": build_scoreboard(make_report(), NOW)}
    r = make_report()
    r["criteria"]["problem_severity"]["band"] = "low"
    b = {"verdict": "dont_proceed", "scoreboard": build_scoreboard(r, NOW)}
    agg = aggregate([a, b])
    assert agg["ideas"] == 2 and agg["verdicts"] == {"validate_first": 1, "dont_proceed": 1}
    assert agg["verified_pct"] == 40
    assert dict(agg["top_red_flags"])["big_active_competitor"] == 2
    assert aggregate([]) == {"ideas": 0}
