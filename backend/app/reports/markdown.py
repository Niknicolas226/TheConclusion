LABELS = {"proceed": "Proceed", "validate_first": "Validate first", "dont_proceed": "Don't proceed"}


def _scoreboard_lines(sb: dict) -> list[str]:
    c = sb["counts"]
    lines = [
        "",
        "## Scoreboard",
        f"- Claims verified: {c['verified']} of {c['claims_total']} ({c['dropped']} dropped, "
        f"{c['assumptions']} unsourced assumptions)",
        f"- Competitors found: {c['competitors']} ({c['competitors_active']} active, "
        f"{c['competitors_abandoned']} abandoned)",
        f"- Red flags: {c['red_flags']}  Green flags: {c['green_flags']}  Limitations: {c['limitations']}",
        f"- Criteria: {c['criteria']}  Votes: {c['votes']}",
    ]
    if sb["red_flags"]:
        lines += ["", "### Red flags"] + [f"- **{f['label']}**: {f['reason']}" for f in sb["red_flags"]]
    if sb["green_flags"]:
        lines += ["", "### Green flags"] + [f"- **{f['label']}**: {f['reason']}" for f in sb["green_flags"]]
    lines += ["", "### Limitations"] + [f"- {x}" for x in sb["limitations"]]
    return lines


def to_markdown(report: dict) -> str:
    v = report["verdict"]
    lines = [
        f"# {report['brief']['title']}",
        "",
        f"**Verdict: {LABELS[v['final']]}** (vote agreement {v['vote_agreement']}, confidence {v['confidence_label']})",
    ]
    if v["disagreement"]:
        lines.append(
            f"> Signals disagree: votes {v['votes']}, judge leans {v['judge_lean']}, neutral leans {v['neutral_lean']}."
        )
    if "scoreboard" in report:
        lines += _scoreboard_lines(report["scoreboard"])
    lines += ["", "## Criteria"]
    for key, c in report["criteria"].items():
        lines.append(f"- **{key}**: {c['band']} - {c['reason']}")
    lines.append(f"\nRough indicator: {report['rough_score']}/100 ({report['rough_score_note']})")
    lines += [
        "", "## Strongest for", report["strongest_for"],
        "", "## Strongest against", report["strongest_against"],
        "", "## Unresolved",
    ]
    lines += [f"- {u}" for u in report["unresolved"]]
    t = report["next_test"]
    lines += [
        "", "## Cheapest next test",
        f"- Assumption: {t['assumption']}", f"- Test: {t['test']}", f"- Cost: {t['cost']} Time: {t['time']}",
        f"- Pass: {t['pass_signal']}", f"- Fail: {t['fail_signal']}",
    ]
    if report.get("pivots"):
        lines += ["", "## Possible pivots"]
        lines += [f"- **{p['title']}**: {p['why']} First test: {p['first_test']}" for p in report["pivots"]]
    lines += ["", "## Possible competitors and alternatives"]
    lines += [
        f"- [{c['name']}]({c['url']}) {c['activity_signal']} (overlap {c.get('overlap', 'unrated')})"
        for c in report["competitors"]
    ]
    s = report["verification"]
    lines += [
        "", "## Evidence check",
        f"{s['verified']} of {s['total']} claims verified against fetched sources; "
        f"{s['downgraded_unknown_url']} dropped (unknown URL), "
        f"{s['downgraded_quote_not_found']} dropped (quote not found), "
        f"{s.get('downgraded_not_supported', 0)} dropped (quote does not support the claim).",
        "", "## Sources",
    ]
    lines += [f"- [{e['id']}] [{e['title']}]({e['url']})" for e in report["evidence"]]
    lines += ["", f"_{report['disclaimer']}_", ""]
    return "\n".join(lines)
