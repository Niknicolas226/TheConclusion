# Print markdown tables comparing every configuration found in eval/results/.
#   cd backend && python -m eval.analyze
# Table 1: evidence quality, agreement, cost. Table 2: per-label flag counts (do "bad" ideas really get more
# red flags?). Table 3: stability across repeated trials (files named <id>.t0.json, <id>.t1.json ...).
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).parent
RESULTS = ROOT / "results"


def load(config_dir: Path) -> list[tuple[str, dict]]:
    return [(f.stem, json.loads(f.read_text(encoding="utf-8"))) for f in sorted(config_dir.glob("*.json"))]


def summarize(config_dir: Path) -> dict:
    rows = load(config_dir)
    total = verified = unknown = no_quote = not_supported = competitors = calls = tokens = latency = 0
    verdicts: Counter = Counter()
    agreements: list[float] = []
    diversity: list[int] = []
    for _, data in rows:
        if "baseline" in data:
            verdicts[data["baseline"]["verdict"]] += 1
            continue
        s = data["verification"]
        total += s["total"]
        verified += s["verified"]
        unknown += s["downgraded_unknown_url"]
        no_quote += s["downgraded_quote_not_found"]
        not_supported += s.get("downgraded_not_supported", 0)
        competitors += len(data["competitors"])
        verdicts[data["verdict"]["final"]] += 1
        agreements.append(data["verdict"]["vote_agreement"])
        diversity.append(data["verdict"].get("voter_diversity", 1))
        u = data.get("usage", {})
        calls += u.get("calls", 0)
        tokens += u.get("input_tokens", 0) + u.get("output_tokens", 0)
        latency += u.get("latency_ms_total", 0)
    n = len(rows)
    full = len(agreements)
    return {
        "n": n,
        "verified_pct": round(100 * verified / total) if total else "-",
        "unknown_url": unknown,
        "quote_not_found": no_quote,
        "not_supported": not_supported,
        "avg_competitors": round(competitors / full, 1) if full and competitors else "-",
        "avg_agreement": round(sum(agreements) / full, 2) if agreements else "-",
        "avg_voter_diversity": round(sum(diversity) / full, 1) if diversity else "-",
        "avg_calls": round(calls / full, 1) if full and calls else "-",
        "avg_tokens": round(tokens / full) if full and tokens else "-",
        "avg_seconds": round(latency / full / 1000, 1) if full and latency else "-",
        "verdicts": dict(verdicts),
    }


def flags_by_label() -> list[str]:
    labels = {i["id"]: i.get("label", "?") for i in json.loads((ROOT / "ideas.json").read_text(encoding="utf-8"))}
    lines = ["", "| config | label | ideas | avg red flags | avg green flags | avg limitations |", "|---|---|---|---|---|---|"]
    for d in sorted(p for p in RESULTS.iterdir() if p.is_dir()):
        groups: dict[str, list[dict]] = defaultdict(list)
        for stem, data in load(d):
            if "scoreboard" in data:
                groups[labels.get(stem.split(".")[0], "?")].append(data["scoreboard"]["counts"])
        for label, counts in sorted(groups.items()):
            avg = lambda k: round(sum(c[k] for c in counts) / len(counts), 2)  # noqa: E731
            lines.append(f"| {d.name} | {label} | {len(counts)} | {avg('red_flags')} | {avg('green_flags')} | {avg('limitations')} |")
    return lines


def stability() -> list[str]:
    lines = ["", "| config | ideas with repeats | same final verdict every time |", "|---|---|---|"]
    for d in sorted(p for p in RESULTS.iterdir() if p.is_dir()):
        by_idea: dict[str, list[str]] = defaultdict(list)
        for stem, data in load(d):
            if re.search(r"\.t\d+$", stem) and "verdict" in data:
                by_idea[stem.split(".")[0]].append(data["verdict"]["final"])
        repeated = {k: v for k, v in by_idea.items() if len(v) > 1}
        if repeated:
            stable = sum(1 for v in repeated.values() if len(set(v)) == 1)
            lines.append(f"| {d.name} | {len(repeated)} | {stable} of {len(repeated)} |")
    return lines


def main() -> None:
    print("| config | n | verified % | unknown URL | quote not found | not supported | avg competitors | avg vote agreement | avg voter providers | avg calls | avg tokens | avg seconds | verdicts |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for d in sorted(p for p in RESULTS.iterdir() if p.is_dir()):
        s = summarize(d)
        print(
            f"| {d.name} | {s['n']} | {s['verified_pct']} | {s['unknown_url']} | {s['quote_not_found']} | {s['not_supported']} "
            f"| {s['avg_competitors']} | {s['avg_agreement']} | {s['avg_voter_diversity']} | {s['avg_calls']} "
            f"| {s['avg_tokens']} | {s['avg_seconds']} | {s['verdicts']} |"
        )
    print("\nFlag counts by ground-truth label")
    print("\n".join(flags_by_label()))
    print("\nStability across repeated trials")
    print("\n".join(stability()))


if __name__ == "__main__":
    main()
