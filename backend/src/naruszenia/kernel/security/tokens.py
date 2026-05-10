"""JWT issuance and verification.

``JwtConfig`` is a frozen dataclass; ``JwtIssuer`` is a frozen dataclass that
holds the config and exposes ``issue_access`` / ``issue_refresh``. No subclass
hierarchy.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt


@dataclass(frozen=True)
class JwtConfig:
    """Static config for token issuance."""

    secret: str
    algorithm: str = "HS256"
    access_ttl_minutes: int = 15
    refresh_ttl_days: int = 7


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
    """Decode and verify ``token``; raises ``jwt.PyJWTError`` on failure."""
    return jwt.decode(token, config.secret, algorithms=[config.algorithm])
