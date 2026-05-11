"""FastAPI router for admin authentication endpoints.

Exposes:
    POST /api/auth/login    — credentials → access token (body) + refresh cookie
    POST /api/auth/refresh  — refresh cookie → new access token
    POST /api/auth/logout   — revoke refresh, clear cookie (idempotent)

Use-case callables are injected via the FastAPI ``Depends(...)`` system.
The composition root overrides the ``_get_*`` providers to supply real
instances. This module does NOT import from ``naruszenia.app``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status

from naruszenia.slices.auth.adapters.driving.schemas import (
    AccessTokenResponse,
    CredentialsRequest,
)
from naruszenia.slices.auth.application.ports.driving import (
    Login,
    Logout,
    RefreshAccessToken,
)
from naruszenia.slices.auth.domain.exceptions import (
    AccountInactiveError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
)

__all__ = [
    "REFRESH_COOKIE_NAME",
    "AuthConfig",
    "AuthDependencies",
    "build_auth_router",
]


REFRESH_COOKIE_NAME = "refresh_token"
REFRESH_COOKIE_MAX_AGE_SECONDS = 7 * 24 * 60 * 60  # 7 days
_INVALID_CREDENTIALS_BODY = {"detail": "invalid_credentials"}


@dataclass(frozen=True)
class AuthConfig:
    """Per-deployment configuration handed to the auth router by composition.

    Attributes:
        login_rate_limit_per_minute: Integer cap on ``POST /api/auth/login``
            requests per IP per minute. The slowapi limit string is derived
            from this value as ``f"{login_rate_limit_per_minute}/minute"``.
            Production default is ``5`` (PRD-018); the composition root may
            set a higher value in development to avoid impeding manual
            testing.
    """

    login_rate_limit_per_minute: int = 5

    @property
    def login_rate_limit_string(self) -> str:
        """Return the slowapi limit string for ``POST /api/auth/login``."""
        return f"{self.login_rate_limit_per_minute}/minute"


@dataclass(frozen=True)
class AuthDependencies:
    """Bundle of use-case callables and the rate-limit decorator.

    Built once by the composition root and handed to :func:`build_auth_router`.
    Composed (not inherited) — slices receive plain values, never
    framework-specific singletons.
    """

    login: Login
    refresh: RefreshAccessToken
    logout: Logout


def build_auth_router(
    deps: AuthDependencies,
    *,
    config: AuthConfig | None = None,
    limiter: Any | None = None,
) -> APIRouter:
    """Construct the FastAPI router for the auth slice.

    Endpoints close over ``deps`` rather than reading them from the FastAPI
    app state, which keeps the slice transparent to inspection in tests.

    Args:
        deps: Bundle of use-case callables wired by the composition root.
        config: Per-deployment rate-limit policy. When ``None``, defaults to
            :class:`AuthConfig` (5/minute for production parity).
        limiter: Optional ``slowapi.Limiter`` instance. When ``None``, no
            rate-limit decoration is applied — tests substitute a fake
            limiter or omit the wiring entirely.

    Returns:
        An :class:`APIRouter` ready to be mounted at app startup.
    """
    router = APIRouter(prefix="/api/auth", tags=["auth"])
    config = config or AuthConfig()

    def _login_dep() -> Login:
        return deps.login

    def _refresh_dep() -> RefreshAccessToken:
        return deps.refresh

    def _logout_dep() -> Logout:
        return deps.logout

    async def login_endpoint(
        request: Request,  # noqa: ARG001 — kept for slowapi decorator wrapping
        body: CredentialsRequest,
        response: Response,
        login_use_case: Login = Depends(_login_dep),
    ) -> AccessTokenResponse:
        """Handle ``POST /api/auth/login``."""
        try:
            result = await login_use_case(email=body.email, password=body.password)
        except InvalidCredentialsError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="invalid_credentials",
            ) from exc
        except AccountInactiveError as exc:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="account_inactive",
            ) from exc

        response.set_cookie(
            key=REFRESH_COOKIE_NAME,
            value=result.refresh_token,
            httponly=True,
            samesite="strict",
            secure=True,
            max_age=REFRESH_COOKIE_MAX_AGE_SECONDS,
            path="/api/auth",
        )
        return AccessTokenResponse(
            access_token=result.access_token,
            expires_in=result.expires_in,
        )

    # chore-quality-pass P1.3 / design.md D6 — slowapi rate limit applied via
    # the wrapped-function pattern (same as the intake + export slices) so
    # tests can substitute a fake limiter and the composition root can keep
    # the limit value in :class:`AuthConfig`.
    if limiter is not None:
        login_endpoint = limiter.limit(config.login_rate_limit_string)(login_endpoint)

    router.add_api_route(
        "/login",
        login_endpoint,
        methods=["POST"],
        response_model=AccessTokenResponse,
        status_code=status.HTTP_200_OK,
        summary="Admin login",
        description=(
            "Verify admin credentials. On success returns an access token in "
            "the JSON body and sets an httpOnly + SameSite=Strict + Secure "
            "refresh-token cookie scoped to /api/auth. Rate limited per "
            "PRD-018 (default 5 req/min/IP in production)."
        ),
        responses={
            401: {"description": "Invalid credentials (timing-attack resistant)."},
            403: {"description": "Account inactive."},
            422: {"description": "Validation error (missing or extra fields)."},
            429: {"description": "Rate limit exceeded."},
        },
    )

    @router.post(
        "/refresh",
        response_model=AccessTokenResponse,
        status_code=status.HTTP_200_OK,
        summary="Refresh access token",
        description=(
            "Exchange the refresh cookie for a new access token. The refresh "
            "cookie is NOT rotated in v1."
        ),
        responses={
            401: {"description": "Refresh token missing, expired, or revoked."},
        },
    )
    async def refresh_endpoint(
        refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
        refresh_use_case: RefreshAccessToken = Depends(_refresh_dep),
    ) -> AccessTokenResponse:
        """Handle ``POST /api/auth/refresh``."""
        if not refresh_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="missing_refresh_token",
            )
        try:
            result = await refresh_use_case(refresh_token=refresh_token)
        except InvalidRefreshTokenError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="invalid_refresh_token",
            ) from exc
        return AccessTokenResponse(
            access_token=result.access_token,
            expires_in=result.expires_in,
        )

    @router.post(
        "/logout",
        status_code=status.HTTP_204_NO_CONTENT,
        summary="Admin logout",
        description=(
            "Revoke the refresh token and clear the cookie. Idempotent — "
            "returns 204 even if the cookie is absent."
        ),
    )
    async def logout_endpoint(
        response: Response,
        refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
        logout_use_case: Logout = Depends(_logout_dep),
    ) -> Response:
        """Handle ``POST /api/auth/logout``."""
        await logout_use_case(refresh_token=refresh_token or "")
        response.delete_cookie(
            key=REFRESH_COOKIE_NAME,
            path="/api/auth",
            httponly=True,
            samesite="strict",
            secure=True,
        )
        response.status_code = status.HTTP_204_NO_CONTENT
        return response

    return router


# Re-exported for tests that want to assert the body shape directly.
INVALID_CREDENTIALS_BODY = _INVALID_CREDENTIALS_BODY
