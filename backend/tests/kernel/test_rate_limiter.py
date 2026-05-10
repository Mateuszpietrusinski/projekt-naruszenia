from __future__ import annotations

from naruszenia.kernel.security.rate_limiter import (
    RateLimiter,
    RateLimiterConfig,
    make_slowapi_limiter,
)


def test_config_holds_limit_string() -> None:
    cfg = RateLimiterConfig(limit="10/minute")
    assert cfg.limit == "10/minute"


def test_fake_satisfies_protocol_structurally() -> None:
    """A class without explicit inheritance still satisfies the Protocol."""

    class FakeRateLimiter:
        def __init__(self) -> None:
            self.calls: list[tuple[str, str]] = []

        def is_rate_limited(self, key: str, config: RateLimiterConfig) -> bool:
            self.calls.append((key, config.limit))
            return len(self.calls) > 3

    limiter: RateLimiter = FakeRateLimiter()
    cfg = RateLimiterConfig(limit="3/minute")
    assert limiter.is_rate_limited("1.1.1.1", cfg) is False
    assert limiter.is_rate_limited("1.1.1.1", cfg) is False
    assert limiter.is_rate_limited("1.1.1.1", cfg) is False
    assert limiter.is_rate_limited("1.1.1.1", cfg) is True


def test_make_slowapi_limiter_returns_object() -> None:
    """Smoke check: the helper constructs without raising and returns something."""
    limiter = make_slowapi_limiter(default_limit="100/minute")
    assert limiter is not None
