"""``RateLimiter`` Protocol + ``RateLimiterConfig`` value object + slowapi helper.

Slices depend on the Protocol — never on slowapi directly. The composition root
calls :func:`make_slowapi_limiter` once, passes the limiter to FastAPI app
state, and provides a Protocol-conforming wrapper to the slice.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

__all__ = ["RateLimiter", "RateLimiterConfig", "make_slowapi_limiter"]


@dataclass(frozen=True)
class RateLimiterConfig:
    """Configuration for a single rate-limited endpoint group.

    Passed from ``composition.py`` into FastAPI routers — slices never read
    ``Settings`` directly.

    Attributes:
        limit: slowapi limit string (e.g. ``"10/minute"``, ``"5/minute"``).
    """

    limit: str


class RateLimiter(Protocol):
    """Driving port: what a FastAPI router depends on for rate-limit checks.

    The concrete implementation is provided by slowapi and wired in
    ``composition.py``. Tests substitute a ``FakeRateLimiter`` (a class that
    structurally satisfies this Protocol) without spinning up a real limiter.
    """

    def is_rate_limited(self, key: str, config: RateLimiterConfig) -> bool:
        """Return ``True`` iff ``key`` has exceeded the limit in ``config``.

        ``key`` is typically the client IP address string. Callers raise
        HTTP ``429 Too Many Requests`` when this returns ``True``. This check
        is synchronous; the actual counter increment happens in the slowapi
        middleware on the request path.
        """
        ...


def make_slowapi_limiter(default_limit: str = "100/minute") -> object:
    """Return a configured slowapi ``Limiter`` instance.

    The return type is :class:`object` because slices and the kernel Protocol
    must not import ``slowapi``. ``composition.py`` receives the concrete
    ``Limiter`` and registers it via ``app.state.limiter`` and the slowapi
    middleware. Callers who need a Protocol-conforming wrapper construct one
    in composition.

    Args:
        default_limit: slowapi default limit string applied to any endpoint
            without an explicit override.

    Returns:
        A ``slowapi.Limiter`` instance, opaquely typed.
    """
    from slowapi import Limiter
    from slowapi.util import get_remote_address

    return Limiter(key_func=get_remote_address, default_limits=[default_limit])
