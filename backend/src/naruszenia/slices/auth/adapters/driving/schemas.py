"""Pydantic request/response schemas for the auth HTTP endpoints.

These live at the HTTP boundary only. Domain code MUST NOT import them.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, EmailStr

__all__ = ["AccessTokenResponse", "CredentialsRequest"]


class CredentialsRequest(BaseModel):
    """Request body for ``POST /api/auth/login``.

    ``model_config["extra"] = "forbid"`` rejects any unexpected field with
    HTTP 422 — mass-assignment hardening (OWASP A04).
    """

    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str


class AccessTokenResponse(BaseModel):
    """Response body for successful login and refresh endpoints.

    ``refresh_token`` is deliberately absent — refresh tokens are sent via
    an httpOnly + SameSite=Strict + Secure cookie only, never in JSON
    (PRD-027).
    """

    access_token: str
    token_type: str = "bearer"  # noqa: S105 — RFC 6750 token-type marker, not a password
    expires_in: int
