"""JWT issuance and verification.

``JwtConfig`` is a frozen dataclass; ``JwtIssuer`` is a frozen dataclass that
holds the config and exposes ``issue_access`` / ``issue_refresh``.
:func:`decode_access` and :func:`decode_refresh` are typed wrappers that
enforce the ``"type"`` claim so a refresh token cannot be used where an
access token is required (and vice versa).

No subclass hierarchy — every type below is a frozen dataclass or a free
function.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

__all__ = [
    "AccessClaims",
    "JwtConfig",
    "JwtIssuer",
    "RefreshClaims",
    "decode_access",
    "decode_refresh",
    "decode_token",
]


@dataclass(frozen=True)
class JwtConfig:
    """Static config for token issuance and verification."""

    secret: str
    algorithm: str = "HS256"
    access_ttl_minutes: int = 15
    refresh_ttl_days: int = 7


@dataclass(frozen=True)
class AccessClaims:
    """Validated claims extracted from a verified access token.

    ``sub`` is the subject (admin user id as string); ``role`` is optional
    (set when :meth:`JwtIssuer.issue_access` was called with a ``role`` claim).
    """

    sub: str
    role: str | None = None
    exp: int = 0
    iat: int = 0


@dataclass(frozen=True)
class RefreshClaims:
    """Validated claims extracted from a verified refresh token."""

    sub: str
    exp: int = 0
    iat: int = 0


@dataclass(frozen=True)
class JwtIssuer:
    """Issues access and refresh tokens. Composed, not inherited."""

    config: JwtConfig

    def issue_access(self, *, subject: str, claims: dict[str, Any] | None = None) -> str:
        """Issue a short-lived access token for ``subject`` with optional extra claims."""
        now = datetime.now(tz=UTC)
        payload: dict[str, Any] = {
            "sub": subject,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=self.config.access_ttl_minutes)).timestamp()),
            "type": "access",
            **(claims or {}),
        }
        return jwt.encode(payload, self.config.secret, algorithm=self.config.algorithm)

    def issue_refresh(self, *, subject: str) -> str:
        """Issue a longer-lived refresh token for ``subject``."""
        now = datetime.now(tz=UTC)
        payload = {
            "sub": subject,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(days=self.config.refresh_ttl_days)).timestamp()),
            "type": "refresh",
        }
        return jwt.encode(payload, self.config.secret, algorithm=self.config.algorithm)


def decode_token(token: str, config: JwtConfig) -> dict[str, Any]:
    """Decode and verify ``token``; raise :class:`jwt.PyJWTError` on failure.

    Generic decode without type-claim enforcement. Use :func:`decode_access`
    or :func:`decode_refresh` from auth code paths so the JWT ``"type"`` claim
    is checked.
    """
    return jwt.decode(token, config.secret, algorithms=[config.algorithm])


def decode_access(token: str, config: JwtConfig) -> AccessClaims:
    """Decode ``token`` and return :class:`AccessClaims`.

    Verifies the signature, expiry, and the ``"type": "access"`` claim. If
    the token's type is anything else (e.g. ``"refresh"``), raises
    :class:`jwt.InvalidTokenError`.

    Raises:
        jwt.InvalidTokenError: when the ``type`` claim is missing or not ``"access"``.
        jwt.ExpiredSignatureError: when the token is expired.
        jwt.PyJWTError: any other verification failure.
    """
    raw = decode_token(token, config)
    if raw.get("type") != "access":
        raise jwt.InvalidTokenError("Expected token type 'access'")
    return AccessClaims(
        sub=str(raw["sub"]),
        role=raw.get("role"),
        exp=int(raw.get("exp", 0)),
        iat=int(raw.get("iat", 0)),
    )


def decode_refresh(token: str, config: JwtConfig) -> RefreshClaims:
    """Decode ``token`` and return :class:`RefreshClaims`.

    Verifies the signature, expiry, and the ``"type": "refresh"`` claim. If
    the token's type is anything else, raises :class:`jwt.InvalidTokenError`.

    Raises:
        jwt.InvalidTokenError: when the ``type`` claim is missing or not ``"refresh"``.
        jwt.ExpiredSignatureError: when the token is expired.
        jwt.PyJWTError: any other verification failure.
    """
    raw = decode_token(token, config)
    if raw.get("type") != "refresh":
        raise jwt.InvalidTokenError("Expected token type 'refresh'")
    return RefreshClaims(
        sub=str(raw["sub"]),
        exp=int(raw.get("exp", 0)),
        iat=int(raw.get("iat", 0)),
    )
