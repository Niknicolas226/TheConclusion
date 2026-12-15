import re

# Provider error bodies sometimes echo request headers or keys. Everything that is logged, traced or
# stored passes through redact() first.
_KEY_SHAPES = re.compile(r"(sk-[A-Za-z0-9_-]{8,}|AIza[0-9A-Za-z_-]{20,}|gsk_[A-Za-z0-9]{10,})")


def redact(text: str, secrets: list[str] | None = None) -> str:
    out = text or ""
    for secret in secrets or []:
        if secret and len(secret) >= 8:
            out = out.replace(secret, "[redacted]")
    return _KEY_SHAPES.sub("[redacted]", out)
