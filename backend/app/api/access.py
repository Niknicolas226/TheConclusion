import hashlib
import hmac
import secrets
from typing import Mapping, Optional


def new_token() -> str:
    return secrets.token_urlsafe(24)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def token_matches(token: Optional[str], stored_hash: str) -> bool:
    # Constant-time comparison. Sessions created before tokens existed have an empty hash: no access.
    if not token or not stored_hash:
        return False
    return hmac.compare_digest(hash_token(token), stored_hash)


def client_ip(headers: Mapping[str, str], peer: str, trusted_hops: int = 0) -> str:
    # With trusted_hops = N reverse proxies you control, the real client is the Nth entry from the RIGHT
    # of X-Forwarded-For (each proxy appends the address it saw). Entries further left are client-supplied
    # and can be forged, so they are ignored. With 0 hops the header is never trusted.
    if trusted_hops <= 0:
        return peer
    parts = [p.strip() for p in headers.get("x-forwarded-for", "").split(",") if p.strip()]
    if len(parts) < trusted_hops:
        return peer
    return parts[-trusted_hops]


def ip_hash(ip: str) -> str:
    return hashlib.sha256(ip.encode("utf-8")).hexdigest()[:16]
