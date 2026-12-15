import re

from rapidfuzz import fuzz


def squash(text: str) -> str:
    text = re.sub(r"[^\w\s]", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def quote_in_text(quote: str, text: str, min_ratio: float = 90, min_words: int = 4, max_words: int = 40) -> bool:
    q, t = squash(quote), squash(text)
    n_words = len(q.split())
    if n_words < min_words or n_words > max_words or not t:
        return False
    if q in t:
        return True
    return fuzz.partial_ratio(q, t) >= min_ratio
