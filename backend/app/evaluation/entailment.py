from typing import Awaitable, Callable

from app.schemas.models import DebaterOutput, EntailmentOutput

# ask(context) -> EntailmentOutput. In the pipeline it is a thin wrapper around the "entailment" role,
# so this module needs no model client and can be tested with a plain function.
Ask = Callable[[str], Awaitable[EntailmentOutput]]


def _safe(text: str) -> str:
    return " ".join((text or "").replace("<", "(").replace(">", ")").split())


def build_pairs(out: DebaterOutput) -> tuple[str, list[str]]:
    ids, lines = [], []
    for c in out.claims:
        if c.verified and c.quote:
            ids.append(c.id)
            lines.append(f"{c.id} | claim: {_safe(c.text)} | quote: {_safe(c.quote)}")
    return "<pairs>\n" + "\n".join(lines) + "\n</pairs>", ids


async def verify_entailment(out: DebaterOutput, ask: Ask) -> DebaterOutput:
    # Third verification gate. The quote exists on the page (gates 1 and 2); does it SUPPORT the claim?
    #   no      -> claim is downgraded to an assumption ("quote_does_not_support")
    #   partial -> claim stays verified but is marked low strength
    #   missing or the check fails -> claim stays verified with entailment=None (unchecked)
    context, ids = build_pairs(out)
    if not ids:
        return out
    try:
        answer = await ask(context)
    except Exception:  # the check is an upgrade, never a reason to kill the debate
        return out
    verdicts = {item.id: item.supports for item in answer.results if item.id in ids}
    claims = []
    for c in out.claims:
        v = verdicts.get(c.id)
        if v == "no":
            c = c.model_copy(update={
                "support": "assumption", "verified": False,
                "downgrade_reason": "quote_does_not_support", "entailment": "no",
            })
        elif v == "partial":
            c = c.model_copy(update={"entailment": "partial", "strength": "low"})
        elif v == "yes":
            c = c.model_copy(update={"entailment": "yes"})
        claims.append(c)
    return out.model_copy(update={"claims": claims})
