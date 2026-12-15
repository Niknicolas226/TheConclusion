from app.reports.diff import diff_reports
from app.research.competitors import build_competitor_table, curate_competitors, generate_queries
from app.research.evidence import Evidence
from app.schemas.models import CuratorItem, CuratorOutput, QueriesOutput

KEYS = ["problem_severity", "existing_alternatives", "build_effort", "adoption_path", "sustainability"]


def rep(final, bands, flags, test):
    return {
        "verdict": {"final": final},
        "criteria": {k: {"band": b} for k, b in zip(KEYS, bands)},
        "scoreboard": {"red_flags": [{"id": f} for f in flags]},
        "unresolved": ["u"],
        "next_test": {"test": test},
    }


def test_diff_shows_verdict_band_and_flag_changes():
    old = rep("validate_first", ["medium"] * 5, ["thin_evidence", "signals_disagree"], "test A")
    new = rep("proceed", ["high", "medium", "medium", "medium", "medium"], ["signals_disagree"], "test B")
    d = diff_reports(old, new)
    assert d["verdict"] == ["validate_first", "proceed"] and d["verdict_changed"] is True
    assert d["bands_changed"] == {"problem_severity": ["medium", "high"]}
    assert d["red_flags_cleared"] == ["thin_evidence"] and d["red_flags_added"] == []
    assert d["next_test_before"] == "test A" and d["next_test_after"] == "test B"


def evidence():
    return [
        Evidence(id="E1", url="https://github.com/a/b", title="a/b", snippet="tool", source_type="github",
                 meta={"stars": 900, "last_push": "2026-09-01T00:00:00Z"}),
        Evidence(id="E2", url="https://blog.test/post", title="A blog post", snippet="opinion", source_type="web"),
        Evidence(id="E3", url="https://news.ycombinator.com/item?id=1", title="HN", source_type="hn"),
    ]


def test_table_carries_structured_activity_fields():
    table = build_competitor_table(evidence())
    assert [c.evidence_id for c in table] == ["E1", "E2"]  # HN is not a competitor
    assert table[0].stars == 900 and table[0].last_push.startswith("2026-09-01")


async def test_curator_keeps_products_and_rates_overlap():
    async def ask(ctx):
        return CuratorOutput(items=[CuratorItem(evidence_id="E1", is_product=True, overlap="high"),
                                    CuratorItem(evidence_id="E2", is_product=False)])

    out = await curate_competitors(build_competitor_table(evidence()), "idea", ask)
    assert [(c.evidence_id, c.overlap) for c in out] == [("E1", "high")]


async def test_curator_never_empties_the_table():
    async def drops_everything(ctx):
        return CuratorOutput(items=[CuratorItem(evidence_id="E1", is_product=False)])

    async def fails(ctx):
        raise RuntimeError("down")

    table = build_competitor_table(evidence())
    assert len(await curate_competitors(table, "idea", drops_everything)) == 2
    assert len(await curate_competitors(table, "idea", fails)) == 2
    assert await curate_competitors([], "idea", fails) == []


async def test_generated_queries_are_trimmed_and_fall_back():
    async def ask(ctx):
        return QueriesOutput(queries=["  one   two ", "", "x" * 200, "a", "b", "c", "d"])

    qs = await generate_queries("idea", ask, ["fallback"])
    assert qs[0] == "one two" and len(qs) == 5 and all(len(q) <= 90 for q in qs)

    async def fails(ctx):
        raise RuntimeError("down")

    assert await generate_queries("idea", fails, ["fallback"]) == ["fallback"]
