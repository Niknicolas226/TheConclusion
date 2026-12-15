from app.evaluation.sources import normalize_url, verification_stats, verify_claims
from app.research.evidence import Evidence
from app.schemas.models import Claim, DebaterOutput

EVIDENCE = [
    Evidence(
        id="E1",
        url="https://www.example.com/report/?utm_source=x",
        title="Report",
        snippet="Teams lose hours every week to manual release checklists in small companies.",
    )
]
def _out(*claims):
    return DebaterOutput(claims=list(claims), key_question="q")


def test_normalize_url_strips_tracking_and_www():
    assert normalize_url("https://www.Example.com/report/?utm_source=x") == "https://example.com/report"


def test_valid_claim_is_verified():
    claim = Claim(
        id="c1", text="t", support="source", source_url="https://example.com/report",
        quote="lose hours every week to manual release checklists",
    )
    result = verify_claims(_out(claim), EVIDENCE)
    assert result.claims[0].verified is True


def test_unknown_url_downgraded():
    claim = Claim(id="c1", text="t", support="source", source_url="https://nowhere.test/x", quote="whatever words here now")
    result = verify_claims(_out(claim), EVIDENCE)
    assert result.claims[0].support == "assumption"
    assert result.claims[0].downgrade_reason == "unknown_url"


def test_real_url_missing_quote_downgraded():
    claim = Claim(
        id="c1", text="t", support="source", source_url="https://example.com/report",
        quote="eighty percent of developers would pay for this",
    )
    result = verify_claims(_out(claim), EVIDENCE)
    assert result.claims[0].downgrade_reason == "quote_not_found"


def test_url_only_mode_skips_quote_check():
    claim = Claim(id="c1", text="t", support="source", source_url="https://example.com/report", quote="not in page at all")
    result = verify_claims(_out(claim), EVIDENCE, quote_check=False)
    assert result.claims[0].verified is True


def test_stats_counts():
    good = Claim(
        id="c1", text="t", support="source", source_url="https://example.com/report",
        quote="lose hours every week to manual release",
    )
    bad = Claim(id="c2", text="t", support="source", source_url="https://nowhere.test", quote="a b c d e f")
    plain = Claim(id="c3", text="t", support="assumption")
    stats = verification_stats([verify_claims(_out(good, bad, plain), EVIDENCE)])
    assert stats == {
        "total": 3, "verified": 1, "assumption": 1, "downgraded_unknown_url": 1, "downgraded_quote_not_found": 0,
        "downgraded_not_supported": 0,
    }
