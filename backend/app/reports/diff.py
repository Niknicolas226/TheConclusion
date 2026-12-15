def diff_reports(old: dict, new: dict) -> dict:
    # What changed between a debate and its follow-up (run after the user reports a test result).
    old_flags = {f["id"] for f in old["scoreboard"]["red_flags"]}
    new_flags = {f["id"] for f in new["scoreboard"]["red_flags"]}
    bands = {
        k: [old["criteria"][k]["band"], new["criteria"][k]["band"]]
        for k in old["criteria"]
        if k in new["criteria"] and old["criteria"][k]["band"] != new["criteria"][k]["band"]
    }
    return {
        "verdict": [old["verdict"]["final"], new["verdict"]["final"]],
        "verdict_changed": old["verdict"]["final"] != new["verdict"]["final"],
        "bands_changed": bands,
        "red_flags_added": sorted(new_flags - old_flags),
        "red_flags_cleared": sorted(old_flags - new_flags),
        "unresolved_before": old["unresolved"],
        "unresolved_after": new["unresolved"],
        "next_test_before": old["next_test"]["test"],
        "next_test_after": new["next_test"]["test"],
    }
