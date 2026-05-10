"""Composable security primitives: bcrypt for passwords, JWT for tokens.

These are utility *functions* and *frozen dataclasses* — not base classes.
Each slice receives only the helpers it needs via composition.
"""

from naruszenia.kernel.security.passwords import hash_password, verify_password
from naruszenia.kernel.security.rate_limiter import (
    RateLimiter,
    RateLimiterConfig,
    make_slowapi_limiter,
)
from naruszenia.kernel.security.tokens import (
    AccessClaims,
    JwtConfig,
    JwtIssuer,
    RefreshClaims,
    decode_access,
    decode_refresh,
    decode_token,
)

__all__ = [
    "AccessClaims",
    "JwtConfig",
    "JwtIssuer",
    "RateLimiter",
    "RateLimiterConfig",
    "RefreshClaims",
    "decode_access",
    "decode_refresh",
    "decode_token",
    "hash_password",
    "make_slowapi_limiter",
    "verify_password",
]
