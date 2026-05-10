"""Driving Protocols — what HTTP adapters call to drive auth use cases."""

from __future__ import annotations

from typing import Protocol

from naruszenia.slices.auth.domain.value_objects import LoginResult


class Login(Protocol):
    """Driving port: verify admin credentials and issue tokens.

    Concrete implementations always:
      * write a ``LOGIN_FAILURE`` audit event on failure (including the
        unknown-email path),
      * write a ``LOGIN_SUCCESS`` audit event on success.

    Raises:
        InvalidCredentialsError: email unknown OR password wrong (single
            exception — caller must NOT distinguish in response shape/timing).
        AccountInactiveError: account exists but ``is_active`` is False.
    """

    async def __call__(self, *, email: str, password: str) -> LoginResult:
        """Verify ``email``/``password`` and return tokens; raise on failure."""
        ...


class RefreshAccessToken(Protocol):
    """Driving port: exchange a valid refresh token for a new access token.

    Implementations do NOT rotate the refresh token in v1 — the same cookie
    remains valid until natural expiry.

    Raises:
        InvalidRefreshTokenError: token is expired, revoked, or malformed.
    """

    async def __call__(self, *, refresh_token: str) -> LoginResult:
        """Decode ``refresh_token``, check revocation, issue new access token."""
        ...


class Logout(Protocol):
    """Driving port: revoke the refresh token and log the logout event.

    Idempotent — returns silently for empty / expired / malformed tokens.
    The HTTP adapter always clears the cookie regardless of the outcome.
    """

    async def __call__(self, *, refresh_token: str) -> None:
        """Revoke ``refresh_token`` (best-effort); never raises."""
        ...
