"""FastAPI dependency factories used by the composition root.

Two responsibilities:

* :func:`make_session_dep` returns a per-request session yielding dependency,
  binding the per-deployment ``async_sessionmaker``. Auto-commit on success,
  rollback on exception.
* :func:`make_require_admin` returns a Depends-compatible callable that
  decodes the ``Authorization: Bearer ...`` JWT (via the kernel
  ``decode_access``) and returns the admin :class:`UserId`.

Both factories are called once during ``_lifespan`` and wired into the per-
slice routers via :mod:`naruszenia.app.wiring`.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator, Awaitable, Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from naruszenia.kernel.security import JwtConfig, decode_access
from naruszenia.kernel.shared_kernel.types import UserId

__all__ = ["make_require_admin", "make_session_dep"]


def make_session_dep(
    factory: async_sessionmaker[AsyncSession],
) -> Callable[[], AsyncIterator[AsyncSession]]:
    """Return a FastAPI dependency that yields a per-request ``AsyncSession``.

    The yielded session auto-commits on a clean exit and rolls back on any
    exception. Callers wire it via ``Depends(session_dep)``.

    Args:
        factory: The composition root's :class:`async_sessionmaker` bound to
            the engine.

    Returns:
        An async-generator function suitable for ``fastapi.Depends``.
    """

    async def _get_session() -> AsyncIterator[AsyncSession]:
        """Open a session for the request lifetime; auto-commit or rollback."""
        async with factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    return _get_session


def make_require_admin(jwt_config: JwtConfig) -> Callable[..., Awaitable[UserId]]:
    """Return a FastAPI dependency that verifies the admin JWT.

    The returned callable resolves to the admin's :class:`UserId` on success;
    on missing, malformed, expired, or wrong-type token it raises HTTP 401.

    Args:
        jwt_config: The kernel :class:`JwtConfig` shared with the auth slice
            so token signatures are mutually verifiable.

    Returns:
        An async dependency callable suitable for ``Depends(require_admin)``.
    """
    bearer = HTTPBearer(auto_error=False)

    async def require_admin(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    ) -> UserId:
        """Decode the bearer token and yield the authenticated admin id."""
        if credentials is None or not credentials.credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="missing_or_invalid_token",
            )
        try:
            claims = decode_access(credentials.credentials, jwt_config)
        except jwt.ExpiredSignatureError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="token_expired",
            ) from exc
        except jwt.PyJWTError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="invalid_token",
            ) from exc
        try:
            return UserId(uuid.UUID(claims.sub))
        except (ValueError, TypeError) as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="invalid_subject",
            ) from exc

    return require_admin
