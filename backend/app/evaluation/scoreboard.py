import re
from collections import Counter
from datetime import datetime, timezone
from typing import Optional

# Every number and flag below is derived from structured data the pipeline already produced.
# Nothing here asks a model for an opinion, so the scoreboard is reproducible and testable.
# Bump RULES_VERSION whenever a rule or threshold changes, so old reports stay comparable.
RULES_VERSION = "1"

THRESHOLDS = {
    "big_competitor_stars": 1000,
    "active_days": 180,
    "abandoned_days": 365,
    "abandoned_min_stars": 100,
    "thin_evidence_sources": 3,
    "verified_support_min": 2,
    "dropped_share_high": 0.4,
    "dropped_min_count": 2,
}

NOT_COVERED = [
    "No real user interviews were done.",
    "Pricing and willingness to pay were not measured.",
    "Closed-source and private competitors are invisible to this search.",
]


def _age_days(iso: str, now: datetime) -> Optional[int]:
    try:
        when = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return max(0, (now - when).days)


def _flag(flag_id: str, label: str, reason: str, evidence_ids: Optional[list[str]] = None) -> dict:
    return {"id": flag_id, "label": label, "reason": reason, "evidence_ids": evidence_ids or []}


def build_scoreboard(report: dict, now: Optional[datetime] = None) -> dict:
    now = now or datetime.now(timezone.utc)
    t = THRESHOLDS
    ver = report["verification"]
    crit = report["criteria"]
    verdict = report["verdict"]
    competitors = report.get("competitors", [])
    evidence = report.get("evidence", [])

    dropped = (
        ver.get("downgraded_unknown_url", 0)
        + ver.get("downgraded_quote_not_found", 0)
        + ver.get("downgraded_not_supported", 0)
    )
    source_claims = ver["verified"] + dropped

    red: list[dict] = []
    green: list[dict] = []

    # --- competitors -------------------------------------------------------------------------
    active_big, abandoned = [], []
    for c in competitors:
        age = _age_days(c.get("last_push", ""), now)
        stars = c.get("stars", 0)
        if age is None:
            continue
        if stars >= t["big_competitor_stars"] and age <= t["active_days"]:
            active_big.append((c, stars, age))
        elif stars >= t["abandoned_min_stars"] and age >= t["abandoned_days"]:
            abandoned.append((c, stars, age))
    for c, stars, age in active_big:
        red.append(_flag(
            "big_active_competitor", "Large, active competitor",
            f"{c['name']} has {stars} stars and was updated {age} days ago.", [c["evidence_id"]],
        ))
    if abandoned:
        names = ", ".join(c["name"] for c, _, _ in abandoned[:3])
        green.append(_flag(
            "abandoned_alternatives", "Alternatives look unmaintained",
            f"{names}: popular once, no updates for a year or more.", [c["evidence_id"] for c, _, _ in abandoned],
        ))

    # --- evidence quality --------------------------------------------------------------------
    if ver["total"] > 0 and ver["verified"] == 0:
        red.append(_flag("no_verified_claims", "No verified claims", "No claim is backed by a checked quote."))
    if len(evidence) < t["thin_evidence_sources"]:
        red.append(_flag(
            "thin_evidence", "Thin evidence", f"Only {len(evidence)} source(s) were found; treat the verdict as weak."
        ))
    if dropped >= t["dropped_min_count"] and source_claims and dropped / source_claims >= t["dropped_share_high"]:
        red.append(_flag(
            "many_sources_rejected", "Many cited sources rejected",
            f"{dropped} of {source_claims} sourced claims failed verification.",
        ))
    supporter_verified = sum(
        1 for m in report["transcript"] if m["role"] == "supporter" for c in m["claims"] if c.get("verified")
    )
    if supporter_verified >= t["verified_support_min"]:
        green.append(_flag(
            "verified_support", "Verified support for the idea",
            f"{supporter_verified} supporting claims are backed by checked quotes.",
        ))

    # --- judgement signals -------------------------------------------------------------------
    if verdict["disagreement"]:
        red.append(_flag(
            "signals_disagree", "Signals disagree",
            f"votes {verdict['votes']}, judge leans {verdict['judge_lean']}, neutral leans {verdict['neutral_lean']}.",
        ))
    if verdict["vote_agreement"] == 1.0 and verdict["n_votes"] >= 2:
        green.append(_flag("unanimous_votes", "Unanimous votes", f"All {verdict['n_votes']} voters agree."))
    for key, c in crit.items():
        if c["band"] == "low":
            red.append(_flag(f"low_{key}", f"Low: {key.replace('_', ' ')}", c["reason"]))
        elif c["band"] == "high":
            green.append(_flag(f"high_{key}", f"High: {key.replace('_', ' ')}", c["reason"]))

    test = report.get("next_test", {})
    if re.search(r"\d", test.get("pass_signal", "")) and re.search(r"\d", test.get("fail_signal", "")):
        green.append(_flag("testable", "Cheap test with numeric signals", test.get("test", "")))

    # --- limitations -------------------------------------------------------------------------
    limits: list[str] = []
    web = [e for e in evidence if e["source_type"] == "web"]
    unread = [e for e in web if not e.get("page_text")]
    if unread:
        limits.append(f"{len(unread)} of {len(web)} web sources had no readable page text (checked against snippets).")
    if not evidence:
        limits.append("No evidence was gathered, so every claim is an assumption.")
    providers = {
        part.strip().split("/")[0]
        for value in report.get("models_used", {}).values()
        for part in str(value).split(",")
        if part.strip()
    }
    if len(providers) == 1 and next(iter(providers)) != "mock":
        limits.append(f"All roles ran on one provider ({next(iter(providers))}); agreement is weaker evidence.")
    if not ver.get("entailment_checked", False):
        limits.append("Quotes were checked to exist on the page, not to support the claim.")
    limits += NOT_COVERED

    # --- counters ----------------------------------------------------------------------------
    sides = {"supporter": Counter(), "opposer": Counter()}
    for m in report["transcript"]:
        for c in m["claims"]:
            kind = "verified" if c.get("verified") else ("rejected" if c.get("downgrade_reason") else "assumption")
            sides[m["role"]][kind] += 1
    return {
        "rules_version": RULES_VERSION,
        "red_flags": red,
        "green_flags": green,
        "limitations": limits,
        "counts": {
            "claims_total": ver["total"],
            "verified": ver["verified"],
            "assumptions": ver["assumption"],
            "dropped": dropped,
            "red_flags": len(red),
            "green_flags": len(green),
            "limitations": len(limits),
            "competitors": len(competitors),
            "competitors_active": sum(
                1 for c in competitors if (_age_days(c.get("last_push", ""), now) or 10**6) <= t["active_days"]
            ),
            "competitors_abandoned": len(abandoned),
            "sources": dict(Counter(e["source_type"] for e in evidence)),
            "unresolved": len(report.get("unresolved", [])),
            "criteria": dict(Counter(c["band"] for c in crit.values())),
            "votes": dict(Counter(verdict["votes"])),
        },
        "pros": {"for_idea": dict(sides["supporter"]), "strongest": report.get("strongest_for", "")},
        "cons": {"against_idea": dict(sides["opposer"]), "strongest": report.get("strongest_against", "")},
    }


def aggregate(items: list[dict]) -> dict:
    # items: [{"verdict": "validate_first", "scoreboard": {...}}, ...] one per finished debate.
    n = len(items)
    if not n:
        return {"ideas": 0}
    red, green = Counter(), Counter()
    for it in items:
        red.update(f["id"] for f in it["scoreboard"]["red_flags"])
        green.update(f["id"] for f in it["scoreboard"]["green_flags"])

    def avg(key: str) -> float:
        return round(sum(it["scoreboard"]["counts"][key] for it in items) / n, 2)

    total = sum(it["scoreboard"]["counts"]["claims_total"] for it in items)
    verified = sum(it["scoreboard"]["counts"]["verified"] for it in items)
    return {
        "ideas": n,
        "verdicts": dict(Counter(it["verdict"] for it in items)),
        "verified_pct": round(100 * verified / total) if total else None,
        "avg_red_flags": avg("red_flags"),
        "avg_green_flags": avg("green_flags"),
        "avg_limitations": avg("limitations"),
        "top_red_flags": red.most_common(5),
        "top_green_flags": green.most_common(5),
    }
