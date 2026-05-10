"""SQLAlchemy 2 (async) implementation of :class:`RefreshTokenStore`."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.kernel.shared_kernel.types import Timestamp, UserId
from naruszenia.slices.auth.adapters.driven.models import refresh_token_table

__all__ = ["SqlalchemyRefreshTokenStore"]


@dataclass(frozen=True)
class SqlalchemyRefreshTokenStore:
    """Tracks active refresh tokens to enable immediate revocation on logout.

    Soft-deletes via ``revoked_at`` — rows are never hard-deleted, preserving
    a forensic record of issued tokens. Composed (not inherited) — no base
    store class.
    """

    session: AsyncSession

    async def add(
        self,
        token_id: str,
        user_id: UserId,
        expires_at: Timestamp,
    ) -> None:
        """Insert an active refresh-token row.

        ``token_id`` is the SHA-256 hex digest of the refresh JWT, computed
        by the login use case.
        """
        await self.session.execute(
            refresh_token_table.insert().values(
                id=token_id,
                user_id=user_id,
                expires_at=expires_at,
                revoked_at=None,
            )
        )

    async def is_active(self, token_id: str) -> bool:
        """Return True iff the row exists, is not revoked, and not expired."""
        result = await self.session.execute(
            select(refresh_token_table.c.id).where(
                refresh_token_table.c.id == token_id,
                refresh_token_table.c.revoked_at.is_(None),
                refresh_token_table.c.expires_at > func.now(),
            )
        )
        return result.first() is not None

    async def revoke(self, token_id: str) -> None:
        """Mark the token revoked (set ``revoked_at = now()``).

        Idempotent — running this against a row that is already revoked or
        does not exist is a no-op (the UPDATE simply affects zero rows).
        """
        await self.session.execute(
            update(refresh_token_table)
            .where(
                refresh_token_table.c.id == token_id,
                refresh_token_table.c.revoked_at.is_(None),
            )
            .values(revoked_at=func.now())
        )
