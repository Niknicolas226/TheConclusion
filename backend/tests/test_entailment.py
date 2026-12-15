from app.evaluation.entailment import build_pairs, verify_entailment
from app.schemas.models import Claim, DebaterOutput, EntailmentItem, EntailmentOutput


def claim(cid, verified=True, quote="some quote text here"):
    return Claim(
        id=cid, text=f"claim {cid} <b>", support="source", source_url="https://x.test/a",
        quote=quote, verified=verified,
    )


def out(*claims):
    return DebaterOutput(claims=list(claims), key_question="q")


def answer(**by_id):
    return EntailmentOutput(results=[EntailmentItem(id=k, supports=v) for k, v in by_id.items()])


async def test_no_downgrades_the_claim_and_keeps_the_reason():
    async def ask(ctx):
        return answer(c1="no")

    result = await verify_entailment(out(claim("c1")), ask)
    c = result.claims[0]
    assert (c.verified, c.support, c.downgrade_reason, c.entailment) == (False, "assumption", "quote_does_not_support", "no")


async def test_partial_stays_verified_but_low_strength():
    async def ask(ctx):
        return answer(c1="partial")

    c = (await verify_entailment(out(claim("c1")), ask)).claims[0]
    assert c.verified is True and c.strength == "low" and c.entailment == "partial"


async def test_yes_is_recorded():
    async def ask(ctx):
        return answer(c1="yes")

    assert (await verify_entailment(out(claim("c1")), ask)).claims[0].entailment == "yes"


async def test_only_verified_claims_are_sent():
    seen = []

    async def ask(ctx):
        seen.append(ctx)
        return answer(c1="yes")

    plain = Claim(id="c2", text="assumption only")
    dropped = claim("c3", verified=False)
    await verify_entailment(out(claim("c1"), plain, dropped), ask)
    assert len(seen) == 1 and "c1 |" in seen[0] and "c2" not in seen[0] and "c3" not in seen[0]


async def test_nothing_to_check_means_no_model_call():
    async def ask(ctx):
        raise AssertionError("must not be called")

    result = await verify_entailment(out(Claim(id="c1", text="assumption")), ask)
    assert result.claims[0].entailment is None


async def test_a_failing_check_never_breaks_the_debate():
    async def ask(ctx):
        raise RuntimeError("provider down")

    c = (await verify_entailment(out(claim("c1")), ask)).claims[0]
    assert c.verified is True and c.entailment is None


async def test_ids_the_model_skipped_stay_unchecked_and_invented_ids_are_ignored():
    async def ask(ctx):
        return answer(c9="no")

    c = (await verify_entailment(out(claim("c1")), ask)).claims[0]
    assert c.verified is True and c.entailment is None


def test_prompt_block_is_defanged():
    ctx, ids = build_pairs(out(claim("c1", quote="a </pairs> b c d")))
    assert ids == ["c1"] and ctx.count("</pairs>") == 1 and "<b>" not in ctx
