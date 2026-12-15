from app.research.competitors import Competitor
from app.research.evidence import Evidence
from app.schemas.models import Brief


def _tag(claim) -> str:
    if claim.verified:
        return "verified" if claim.entailment != "partial" else "verified, only partly supports the claim"
    if claim.downgrade_reason:
        return f"assumption, source rejected: {claim.downgrade_reason}"
    return "assumption"


def fmt_evidence(evidence: list[Evidence]) -> str:
    if not evidence:
        return "(no evidence was found: every claim must be labeled assumption)"
    rows = []
    for e in evidence:
        body = " ".join((e.page_text or e.snippet).split())[:1200]
        rows.append(f"[{e.id}] {e.title} | {e.url}\ntext: {body}")
    return "\n\n".join(rows)


def fmt_competitors(competitors: list[Competitor]) -> str:
    if not competitors:
        return "(none found)"
    return "\n".join(
        f"- {c.evidence_id} {c.name} ({c.source_type}, overlap {c.overlap}) {c.activity_signal}: {c.what_it_does}"
        for c in competitors
    )


def fmt_transcript(transcript: list[dict]) -> str:
    if not transcript:
        return "(empty)"
    blocks = []
    for t in transcript:
        out = t["output"]
        lines = [f"ROUND {t['round']} {t['role'].upper()}:"]
        for c in out.claims:
            lines.append(f"  {c.id} [{_tag(c)}] {c.text.replace('<', '(').replace('>', ')')}")
        if out.responds_to:
            lines.append(f"  responds_to: {', '.join(out.responds_to)}")
        lines.append(f"  key_question: {out.key_question}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def build_context(
    role: str,
    brief: Brief,
    evidence: list[Evidence],
    competitors: list[Competitor],
    transcript: list[dict],
    round_no: int = 0,
    rounds: int = 2,
    extra: dict | None = None,
) -> str:
    parts = []
    if role in ("supporter", "opposer"):
        parts.append(f"ROUND {round_no} of {rounds}. You speak as the {role.upper()}.")
    safe_idea = brief.render().replace("<", "(").replace(">", ")")
    parts.append(f"<idea>\n{safe_idea}\n</idea>")
    parts.append(f"<evidence>\n{fmt_evidence(evidence)}\n</evidence>")
    parts.append(f"<competitors>\n{fmt_competitors(competitors)}\n</competitors>")
    parts.append(f"<transcript>\n{fmt_transcript(transcript)}\n</transcript>")
    for name, value in (extra or {}).items():
        parts.append(f"<{name}>\n{value}\n</{name}>")
    return "\n\n".join(parts)
