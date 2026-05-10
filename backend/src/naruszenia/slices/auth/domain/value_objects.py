"""Value objects produced by the auth use cases."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LoginResult:
    """Result of a successful login or token refresh.

    Never persisted. The HTTP adapter sends ``access_token`` and
    ``expires_in`` in the JSON body and writes ``refresh_token`` to an
    httpOnly + SameSite=Strict + Secure cookie — the refresh token is
    NEVER returned in the response body.
    """

    access_token: str
    refresh_token: str
    expires_in: int
