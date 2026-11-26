"""Unit tests for the in-process rate limiter."""
from __future__ import annotations

import time

from app.core.rate_limit import RateLimiter


def test_blocks_after_limit_and_clear_resets():
    limiter = RateLimiter()
    assert limiter.check("login:ip", limit=2, window_seconds=60) == (True, 0)
    assert limiter.check("login:ip", limit=2, window_seconds=60) == (True, 0)
    allowed, retry = limiter.check("login:ip", limit=2, window_seconds=60)
    assert allowed is False
    assert 0 < retry <= 60
    limiter.clear("login:ip")
    assert limiter.check("login:ip", limit=2, window_seconds=60)[0] is True


def test_old_hits_expire_outside_window():
    limiter = RateLimiter()
    limiter.check("key", limit=1, window_seconds=60)
    # Force the recorded hit to be older than the window.
    limiter._hits["key"][0] = time.monotonic() - 120
    assert limiter.check("key", limit=1, window_seconds=60) == (True, 0)


def test_limits_are_keyed_independently():
    limiter = RateLimiter()
    limiter.check("a", limit=1, window_seconds=60)
    assert limiter.check("a", limit=1, window_seconds=60)[0] is False
    assert limiter.check("b", limit=1, window_seconds=60)[0] is True
