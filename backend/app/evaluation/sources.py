from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from app.evaluation.quotes import quote_in_text
from app.research.evidence import Evidence
from app.schemas.models import Claim, DebaterOutput


def normalize_url(url: str) -> str:
    try:
        p = urlparse(url.strip())
        query = [(k, v) for k, v in parse_qsl(p.query) if not k.startswith("utm_")]
        host = (p.hostname or "").lower().removeprefix("www.")
        if p.port:
            host = f"{host}:{p.port}"
        return urlunparse((p.scheme.lower(), host, p.path.rstrip("/"), "", urlencode(query), ""))
    except ValueError:
        return ""


def _downgrade(claim: Claim, reason: str) -> Claim:
    return claim.model_copy(update={"support": "assumption", "verified": False, "downgrade_reason": reason})


def verify_claims(out: DebaterOutput, evidence: list[Evidence], quote_check: bool = True) -> DebaterOutput:
    # Gate 1: the URL must exist in the evidence list. Gate 2: the quote must appear in that page's text.
    # Gate 3 (does the quote SUPPORT the claim?) is evaluation/entailment.py and needs a model call.
    by_url = {normalize_url(e.url): e for e in evidence}
    verified: list[Claim] = []
    for claim in out.claims:
        if claim.support == "assumption":
            verified.append(claim.model_copy(update={"verified": False, "downgrade_reason": None}))
            continue
        ev = by_url.get(normalize_url(claim.source_url or ""))
        if ev is None:
            verified.append(_downgrade(claim, "unknown_url"))
            continue
        if quote_check:
            haystack = f"{ev.page_text} {ev.snippet}"
            if not claim.quote or not quote_in_text(claim.quote, haystack):
                verified.append(_downgrade(claim, "quote_not_found"))
                continue
        verified.append(claim.model_copy(update={"verified": True, "downgrade_reason": None}))
    return out.model_copy(update={"claims": verified})


def verification_stats(outputs: list[DebaterOutput]) -> dict:
    stats = {
        "total": 0,
        "verified": 0,
        "assumption": 0,
        "downgraded_unknown_url": 0,
        "downgraded_quote_not_found": 0,
        "downgraded_not_supported": 0,
    }
    for out in outputs:
        for c in out.claims:
            stats["total"] += 1
            if c.verified:
                stats["verified"] += 1
            elif c.downgrade_reason == "unknown_url":
                stats["downgraded_unknown_url"] += 1
            elif c.downgrade_reason == "quote_not_found":
                stats["downgraded_quote_not_found"] += 1
            elif c.downgrade_reason == "quote_does_not_support":
                stats["downgraded_not_supported"] += 1
            else:
                stats["assumption"] += 1
    return stats
