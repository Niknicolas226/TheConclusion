import asyncio
import ipaddress
import socket
from typing import Awaitable, Callable, Optional
from urllib.parse import urljoin, urlparse

import httpx

MAX_HOPS = 4
MAX_BYTES = 1_500_000
ALLOWED_PORTS = (None, 80, 443)

# get(url) -> (status, headers, body_bytes). Injected so the redirect logic can be tested offline.
Getter = Callable[[str], Awaitable[tuple[int, dict, bytes]]]


def is_public_url(url: str, resolver=socket.getaddrinfo) -> bool:
    # SSRF guard: http(s) only, default ports only, no credentials in the URL, and every address the
    # host resolves to must be public. Called for the first URL AND for every redirect hop.
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return False
        if parsed.username or parsed.password or parsed.port not in ALLOWED_PORTS:
            return False
        for info in resolver(parsed.hostname, None):
            ip = ipaddress.ip_address(info[4][0])
            if getattr(ip, "ipv4_mapped", None):
                ip = ip.ipv4_mapped
            if (
                ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
                or ip.is_multicast or ip.is_unspecified
            ):
                return False
        return True
    except Exception:
        return False


async def follow(
    url: str,
    get: Getter,
    is_public: Callable[[str], bool] = is_public_url,
    max_hops: int = MAX_HOPS,
) -> Optional[tuple[str, int, dict, bytes]]:
    # Manual redirect loop: the automatic one would follow a public URL into an internal address.
    for _ in range(max_hops + 1):
        if not await asyncio.to_thread(is_public, url):
            return None
        status, headers, body = await get(url)
        if status in (301, 302, 303, 307, 308):
            location = headers.get("location")
            if not location:
                return None
            url = urljoin(url, location)
            continue
        return url, status, headers, body
    return None  # too many redirects


async def _httpx_get(url: str) -> tuple[int, dict, bytes]:
    async with httpx.AsyncClient(
        timeout=15, follow_redirects=False, headers={"User-Agent": "TheConclusionBot/0.2"}
    ) as client:
        async with client.stream("GET", url) as resp:
            body = b""
            async for chunk in resp.aiter_bytes():
                body += chunk
                if len(body) > MAX_BYTES:  # never buffer an unbounded response
                    break
            return resp.status_code, {k.lower(): v for k, v in resp.headers.items()}, body[:MAX_BYTES]


async def fetch_text(url: str, max_chars: int = 6000, get: Getter = _httpx_get) -> str:
    import trafilatura

    try:
        result = await follow(url, get)
        if result is None:
            return ""
        _, status, headers, body = result
        if status != 200 or "text/html" not in headers.get("content-type", ""):
            return ""
        html = body.decode("utf-8", errors="replace")
        text = await asyncio.to_thread(trafilatura.extract, html)
        return (text or "")[:max_chars]
    except Exception:
        return ""
