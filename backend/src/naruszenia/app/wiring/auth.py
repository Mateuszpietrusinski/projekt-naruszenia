"""Wire the auth slice into the FastAPI app.

The auth use cases each take an ``AsyncSession`` collaborator. To keep
the slice's router signature (``AuthDependencies(login, refresh, logout)``)
unchanged, this wiring exposes three async callables that each open a fresh
session per request, build the slice adapters against that session, call the
real use case, and commit. Expected domain exceptions still commit any audit
events written along the way before propagating.
"""

from __future__ import annotations

from fastapi import FastAPI

from naruszenia.app.composition import AppContext
from naruszenia.kernel.observability.sqlalchemy_audit_log import SqlalchemyAuditLog
from naruszenia.slices.auth.adapters.driven.sqlalchemy_admin_user_repository import (
    SqlalchemyAdminUserRepository,
)
from naruszenia.slices.auth.adapters.driven.sqlalchemy_refresh_token_store import (
    SqlalchemyRefreshTokenStore,
)
from naruszenia.slices.auth.adapters.driving.http import (
    AuthConfig,
    AuthDependencies,
    build_auth_router,
)
from naruszenia.slices.auth.application.use_cases.login import make_login
from naruszenia.slices.auth.application.use_cases.logout import make_logout
from naruszenia.slices.auth.application.use_cases.refresh import make_refresh_access_token
from naruszenia.slices.auth.domain.exceptions import (
    AccountInactiveError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
)
from naruszenia.slices.auth.domain.value_objects import LoginResult

__all__ = ["wire_auth"]


def wire_auth(app: FastAPI, ctx: AppContext) -> None:
    """Mount the auth router on ``app``.

    Constructs three session-per-request wrappers that satisfy the
    ``Login`` / ``RefreshAccessToken`` / ``Logout`` driving Protocols. Each
    wrapper opens its own ``AsyncSession``, builds repos + audit log against
    that session, runs the real use case, and commits.
    """
    access_ttl_seconds = ctx.settings.jwt_access_token_ttl_minutes * 60

    async def login(*, email: str, password: str) -> LoginResult:
        async with ctx.session_factory() as session:
            user_repo = SqlalchemyAdminUserRepository(session=session)
            token_store = SqlalchemyRefreshTokenStore(session=session)
            audit_log = SqlalchemyAuditLog(session=session)
            real = make_login(
                user_repo=user_repo,
                token_store=token_store,
                audit_log=audit_log,
                jwt_issuer=ctx.jwt_issuer,
                access_ttl_seconds=access_ttl_seconds,
            )
            try:
                result = await real(email=email, password=password)
            except (InvalidCredentialsError, AccountInactiveError):
                # Audit event was already written; persist it.
                await session.commit()
                raise
            except Exception:
                await session.rollback()
                raise
            await session.commit()
            return result

    async def refresh(*, refresh_token: str) -> LoginResult:
        async with ctx.session_factory() as session:
            token_store = SqlalchemyRefreshTokenStore(session=session)
            audit_log = SqlalchemyAuditLog(session=session)
            real = make_refresh_access_token(
                token_store=token_store,
                audit_log=audit_log,
                jwt_issuer=ctx.jwt_issuer,
                jwt_config=ctx.jwt_config,
                access_ttl_seconds=access_ttl_seconds,
            )
            try:
                result = await real(refresh_token=refresh_token)
            except InvalidRefreshTokenError:
                await session.commit()
                raise
            except Exception:
                await session.rollback()
                raise
            await session.commit()
            return result

    async def logout(*, refresh_token: str) -> None:
        async with ctx.session_factory() as session:
            token_store = SqlalchemyRefreshTokenStore(session=session)
            audit_log = SqlalchemyAuditLog(session=session)
            real = make_logout(
                token_store=token_store,
                audit_log=audit_log,
                jwt_config=ctx.jwt_config,
            )
            try:
                await real(refresh_token=refresh_token)
            except Exception:
                await session.rollback()
                raise
            await session.commit()

    deps = AuthDependencies(login=login, refresh=refresh, logout=logout)
    auth_config = AuthConfig(
        login_rate_limit_per_minute=ctx.settings.login_rate_limit_per_minute,
    )
    app.include_router(build_auth_router(deps, config=auth_config, limiter=ctx.rate_limiter))
