# Build a BLIND comparison sheet (baseline vs debate_full) with random A/B order, plus a separate answer key.
#   cd backend && python -m eval.make_rating_sheet
import json
import random
from pathlib import Path

from app.reports.markdown import to_markdown

ROOT = Path(__file__).parent


def render_baseline(data: dict) -> str:
    b = data["baseline"]
    lines = [f"Verdict: {b['verdict']}", "", "Pros:"] + [f"- {x}" for x in b["pros"]]
    lines += ["", "Cons:"] + [f"- {x}" for x in b["cons"]] + ["", "Next steps:"] + [f"- {x}" for x in b["next_steps"]]
    return "\n".join(lines)


def main() -> None:
    rng = random.Random(42)
    sheet: list[str] = [
        "# Blind rating sheet",
        "",
        "Rate A and B from 1-5 on: taught me something new / next step is actionable / claims are sourced.",
        "",
    ]
    key: dict[str, dict] = {}
    for path in sorted((ROOT / "results" / "baseline").glob("*.json")):
        other = ROOT / "results" / "debate_full" / path.name
        if not other.exists():
            continue
        base = render_baseline(json.loads(path.read_text(encoding="utf-8")))
        deb = to_markdown(json.loads(other.read_text(encoding="utf-8")))
        pair = [("baseline", base), ("debate_full", deb)]
        rng.shuffle(pair)
        key[path.stem] = {"A": pair[0][0], "B": pair[1][0]}
        sheet += [f"## Idea {path.stem}", "", "### Response A", pair[0][1], "", "### Response B", pair[1][1], "", "---", ""]
    (ROOT / "rating_sheet.md").write_text("\n".join(sheet), encoding="utf-8")
    (ROOT / "rating_key.json").write_text(json.dumps(key, indent=2), encoding="utf-8")
    print(f"wrote rating_sheet.md and rating_key.json for {len(key)} ideas")


if __name__ == "__main__":
    main()
