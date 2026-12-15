import asyncio
import threading


from app.api.access import client_ip, hash_token, new_token, token_matches
from app.llm.router import DailyCap, DailyCapReached
from app.llm.secrets import redact
from app.orchestrator.events import EventBus
from app.orchestrator.keystore import KeyStore
from app.research.fetch import follow, is_public_url


def fake_resolver(mapping):
    def resolve(host, port):
        return [(2, 1, 6, "", (mapping[host], 0))]

    return resolve


PUBLIC = fake_resolver({"example.com": "93.184.216.34", "evil.test": "127.0.0.1", "lan.test": "192.168.1.5",
                        "meta.test": "169.254.169.254", "v6.test": "::ffff:10.0.0.1"})


def test_is_public_url_blocks_internal_targets_and_odd_urls():
    ok = lambda u: is_public_url(u, PUBLIC)  # noqa: E731
    assert ok("https://example.com/a")
    assert not ok("http://evil.test/")  # loopback
    assert not ok("http://lan.test/")  # private
    assert not ok("http://meta.test/latest")  # link-local metadata address
    assert not ok("http://v6.test/")  # IPv4-mapped private address
    assert not ok("ftp://example.com/")
    assert not ok("https://user:pw@example.com/")
    assert not ok("https://example.com:8443/")
    assert not ok("https://unknown.test/")  # does not resolve


async def test_redirect_into_an_internal_address_is_blocked():
    fetched = []

    async def get(url):
        fetched.append(url)
        if url == "https://example.com/start":
            return 302, {"location": "http://evil.test/secret"}, b""
        return 200, {}, b"INTERNAL"

    result = await follow("https://example.com/start", get, is_public=lambda u: is_public_url(u, PUBLIC))
    assert result is None and fetched == ["https://example.com/start"]


async def test_safe_redirects_are_followed_and_relative_locations_resolved():
    async def get(url):
        if url.endswith("/a"):
            return 301, {"location": "/b"}, b""
        return 200, {"content-type": "text/html"}, b"ok"

    final, status, _, body = await follow("https://example.com/a", get, is_public=lambda u: True)
    assert final == "https://example.com/b" and status == 200 and body == b"ok"


async def test_redirect_loops_stop():
    async def get(url):
        return 302, {"location": url}, b""

    assert await follow("https://example.com/x", get, is_public=lambda u: True, max_hops=3) is None


def test_daily_cap_is_exact_under_concurrent_threads(tmp_path):
    cap = DailyCap(str(tmp_path), cap=100)
    ok, refused = [], []

    def worker():
        for _ in range(25):
            try:
                cap.take()
                ok.append(1)
            except DailyCapReached:
                refused.append(1)

    threads = [threading.Thread(target=worker) for _ in range(8)]  # 200 attempts against a cap of 100
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(ok) == 100 and len(refused) == 100 and cap.used() == 100


def test_session_tokens():
    token = new_token()
    stored = hash_token(token)
    assert token_matches(token, stored)
    assert not token_matches("wrong", stored) and not token_matches(None, stored) and not token_matches(token, "")
    assert token not in stored


def test_client_ip_only_trusts_the_header_through_your_own_proxies():
    h = {"x-forwarded-for": "6.6.6.6, 203.0.113.9"}  # 6.6.6.6 was typed by the client, 203.0.113.9 added by us
    assert client_ip(h, "10.0.0.1", trusted_hops=0) == "10.0.0.1"
    assert client_ip(h, "10.0.0.1", trusted_hops=1) == "203.0.113.9"
    assert client_ip(h, "10.0.0.1", trusted_hops=2) == "6.6.6.6"
    assert client_ip(h, "10.0.0.1", trusted_hops=5) == "10.0.0.1"
    assert client_ip({}, "10.0.0.1", trusted_hops=1) == "10.0.0.1"


def test_redact_removes_known_and_key_shaped_secrets():
    text = "401 for key sk-ant-abcdefgh1234 and AIzaSyA1234567890123456789 and mine-custom-secret-1"
    out = redact(text, ["mine-custom-secret-1"])
    assert "abcdefgh" not in out and "AIzaSy" not in out and "custom-secret" not in out
    assert redact("short", ["abc"]) == "short"  # very short strings are not treated as secrets


def test_keystore_take_drop_and_expiry():
    now = [0.0]
    store = KeyStore(ttl_s=10, clock=lambda: now[0])
    store.put("s1", {"keys": {"openai": "k"}})
    assert store.get("s1") == {"keys": {"openai": "k"}}
    assert store.take("s1") == {"keys": {"openai": "k"}} and store.take("s1") is None
    store.put("s2", {"a": 1})
    now[0] = 11.0
    assert store.get("s2") is None  # expired
    store.put("s3", {"a": 1})
    store.drop("s3")
    assert store.get("s3") is None


async def test_event_bus_delivers_in_order_and_ends():
    bus = EventBus()
    got = []

    async def listen():
        async for ev in bus.subscribe("s1"):
            got.append(ev)

    task = asyncio.create_task(listen())
    await asyncio.sleep(0)
    bus.publish("s1", {"type": "message", "role": "supporter"})
    bus.publish("other", {"type": "message", "role": "ignored"})
    bus.publish("s1", {"type": "status", "status": "completed"})
    bus.close("s1")
    await asyncio.wait_for(task, 1)
    assert [e.get("role") or e.get("status") or e["type"] for e in got] == ["supporter", "completed", "end"]
    assert "s1" not in bus._subs  # no leak after the subscriber left


async def test_slow_subscriber_does_not_block_publishers():
    bus = EventBus(max_queue=2)
    agen = bus.subscribe("s1")
    first = asyncio.create_task(agen.__anext__())
    await asyncio.sleep(0)
    for i in range(10):
        bus.publish("s1", {"type": "message", "n": i})  # must not raise or block
    assert (await first)["n"] == 0
    await agen.aclose()
