"""Small in-process rate limiter suitable for a single uvicorn worker.

For multi-worker production deployments replace this with a Redis-backed store.
It is used for login and password-reset endpoints to slow brute-force attempts.
"""
from __future__ import annotations

import time
import threading
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse

from starlette.middleware.base import BaseHTTPMiddleware


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] < now - window_seconds:
                hits.popleft()
            if len(hits) >= limit:
                return False, max(1, int(window_seconds - (now - hits[0])))
            hits.append(now)
            return True, 0

    def clear(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)


limiter = RateLimiter()

RATE_RULES = {
    "/api/auth/login": (8, 300),
    "/api/auth/register": (6, 300),
    "/api/auth/forgot-password": (5, 600),
    "/api/auth/reset-password": (8, 600),
    "/api/auth/refresh": (30, 300),
}


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        rule = RATE_RULES.get(request.url.path)
        if rule:
            client = request.client.host if request.client else "unknown"
            key = f"{request.url.path}:{client}"
            allowed, retry = limiter.check(key, *rule)
            if not allowed:
                return JSONResponse(
                    status_code=429,
                    content={"error": {"code": "rate_limited", "message": "Too many requests. Please try again later."}},
                    headers={"Retry-After": str(retry)},
                )
        return await call_next(request)
