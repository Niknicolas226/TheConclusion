from app.evaluation.quotes import quote_in_text

PAGE = "Developers report spending hours each week on repetitive tooling tasks, and most teams still use scripts."


def test_exact_quote_passes():
    assert quote_in_text("spending hours each week on repetitive tooling tasks", PAGE)


def test_case_and_punctuation_tolerant():
    assert quote_in_text("Spending hours each week on repetitive tooling tasks!", PAGE)


def test_fabricated_quote_fails():
    assert not quote_in_text("users love this product and pay five hundred dollars", PAGE)


def test_too_short_quote_fails():
    assert not quote_in_text("hours each", PAGE)
