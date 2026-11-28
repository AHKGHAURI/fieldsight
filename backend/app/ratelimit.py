"""Per-client request limits for the endpoints that cost money (LLM wording, voice) or heavy work (analysis).

In memory, sliding window: enough for one server process. Behind a proxy (Hugging Face Spaces, Render,
Nginx...) set TRUST_PROXY=true so the client's address is read from X-Forwarded-For instead of the proxy's.
Each proxy APPENDS the address it saw, so the trustworthy entry is counted from the right: with
TRUSTED_PROXY_HOPS=1 (one proxy in front of us) it is the last one. The first entries are whatever the client
sent and could be faked to dodge the limits.
"""
import threading
import time
from collections import deque

from fastapi import HTTPException, Request

from . import config

_lock = threading.Lock()
_hits: dict[tuple[str, str], deque] = {}
_last_sweep = 0.0


def client_key(request: Request) -> str:
    if config.TRUST_PROXY:
        hops = [h.strip() for h in request.headers.get("x-forwarded-for", "").split(",") if h.strip()]
        if hops:
            return hops[-min(config.TRUSTED_PROXY_HOPS, len(hops))]
    return request.client.host if request.client else "unknown"


def _sweep(now: float) -> None:
    """Forget clients that have been quiet for a while, so memory does not grow forever."""
    global _last_sweep
    if now - _last_sweep < 300:
        return
    _last_sweep = now
    for key in [k for k, q in _hits.items() if not q or now - q[-1] > 3600]:
        del _hits[key]


def check(bucket: str, key: str, limit: int, window_s: float, now: float | None = None) -> float | None:
    """Record one request. Returns None if allowed, else the seconds until the next one is allowed."""
    now = time.monotonic() if now is None else now
    with _lock:
        _sweep(now)
        q = _hits.setdefault((bucket, key), deque())
        while q and now - q[0] >= window_s:
            q.popleft()
        if len(q) >= limit:
            return window_s - (now - q[0])
        q.append(now)
        return None


def limit(bucket: str):
    """FastAPI dependency: at most config.RATE_LIMITS[bucket] = (requests, seconds) per client."""
    def dependency(request: Request) -> None:
        requests, window_s = config.RATE_LIMITS[bucket]
        if requests <= 0:  # 0 = no limit
            return
        wait = check(bucket, client_key(request), requests, window_s)
        if wait is not None:
            raise HTTPException(status_code=429, detail="Too many requests; please wait a moment and try again",
                                headers={"Retry-After": str(max(1, round(wait)))})
    return dependency


def reset() -> None:
    """Tests: forget all recorded requests."""
    with _lock:
        _hits.clear()
