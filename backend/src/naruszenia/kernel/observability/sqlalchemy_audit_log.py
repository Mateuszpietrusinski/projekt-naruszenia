"""SQLAlchemy-backed ``AuditLog`` adapter.

Composed (not inherited): wraps an :class:`AsyncSession` and inserts one row
per :meth:`append` call. Does NOT commit — the caller owns the transaction so
audit writes are atomic with the surrounding business operation.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.kernel.observability.audit_event import AuditEntry
from naruszenia.kernel.observability.models import audit_event_table

__all__ = ["SqlalchemyAuditLog"]


@dataclass(frozen=True)
class SqlalchemyAuditLog:
    """Persists :class:`AuditEntry` instances to the ``audit_event`` table.

    Constructed per-request with the same :class:`AsyncSession` as the
    enclosing business transaction. Does not commit; the caller owns the
    transaction. Failures propagate so the caller can roll back atomically.
    """

    session: AsyncSession

    async def append(self, entry: AuditEntry) -> None:
        """Insert one row into ``audit_event`` using the bound session.

        Raises:
            sqlalchemy.exc.SQLAlchemyError: any database-level failure. The
                caller's transaction MUST be rolled back when this propagates.
        """
        await self.session.execute(
            audit_event_table.insert().values(
                id=entry.id,
                incident_id=entry.incident_id,
                actor_id=entry.actor_id,
                actor_ip=entry.actor_ip,
                event_type=entry.event_type.value,
                payload=entry.payload,
                occurred_at=entry.occurred_at,
            )
        )
