"""SQLAlchemy 2 (async) implementation of :class:`AdminUserRepository`."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.kernel.shared_kernel.types import Email, Timestamp, UserId
from naruszenia.slices.auth.adapters.driven.models import admin_user_table
from naruszenia.slices.auth.domain.entities import AdminUser

__all__ = ["SqlalchemyAdminUserRepository"]


@dataclass(frozen=True)
class SqlalchemyAdminUserRepository:
    """Reads and updates admin user records via an async SQLAlchemy session.

    Composed (not inherited) with the session passed in by the composition
    root per request. There is NO base repository class — each slice owns
    its own narrow repository class.
    """

    session: AsyncSession

    async def find_by_email(self, email: Email) -> AdminUser | None:
        """Return the admin matching ``email``, or ``None`` if not found."""
        result = await self.session.execute(
            select(admin_user_table).where(admin_user_table.c.email == str(email))
        )
        row = result.mappings().one_or_none()
        if row is None:
            return None
        last_login = row["last_login_at"]
        return AdminUser(
            id=UserId(row["id"]),
            email=Email(row["email"]),
            password_hash=row["password_hash"],
            is_active=bool(row["is_active"]),
            last_login_at=Timestamp(last_login) if last_login is not None else None,
        )

    async def update_last_login(self, user_id: UserId, at: Timestamp) -> None:
        """Persist the ``last_login_at`` timestamp for ``user_id``."""
        await self.session.execute(
            update(admin_user_table)
            .where(admin_user_table.c.id == user_id)
            .values(last_login_at=at)
        )
