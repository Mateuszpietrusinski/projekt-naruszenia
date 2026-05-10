"""SQLAlchemy adapter that DELETEs rows beyond the retention window.

Order matters: ``audit_event`` rows are deleted first. The kernel's
``audit_event.incident_id`` FK is ``ON DELETE SET NULL``, so deleting an
``incident`` after its audit_event rows are gone is safe (no cascade
needed and no constraint violation).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, cast

from sqlalchemy import delete, func, select
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.kernel.observability.models import audit_event_table
from naruszenia.slices.audit_log.adapters.driven._incident_table import (
    incident_table_proxy,
)

__all__ = ["SqlalchemyRetentionEnforcer"]


@dataclass(frozen=True)
class SqlalchemyRetentionEnforcer:
    """Concrete ``RetentionEnforcer`` adapter — hard DELETE with rowcount."""

    session: AsyncSession

    async def delete_old_audit_events(self, older_than: datetime) -> int:
        """``DELETE FROM audit_event WHERE occurred_at < :older_than``."""
        stmt = delete(audit_event_table).where(audit_event_table.c.occurred_at < older_than)
        result = await self.session.execute(stmt)
        return int(cast(CursorResult[Any], result).rowcount or 0)

    async def delete_old_incidents(self, older_than: datetime) -> int:
        """``DELETE FROM incident WHERE report_date < :older_than``."""
        table = incident_table_proxy()
        stmt = delete(table).where(table.c.report_date < older_than)
        result = await self.session.execute(stmt)
        return int(cast(CursorResult[Any], result).rowcount or 0)

    async def count_old_audit_events(self, older_than: datetime) -> int:
        """Count audit_event rows that would be deleted by ``delete_old_audit_events``."""
        stmt = (
            select(func.count())
            .select_from(audit_event_table)
            .where(audit_event_table.c.occurred_at < older_than)
        )
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def count_old_incidents(self, older_than: datetime) -> int:
        """Count incident rows that would be deleted by ``delete_old_incidents``."""
        table = incident_table_proxy()
        stmt = select(func.count()).select_from(table).where(table.c.report_date < older_than)
        result = await self.session.execute(stmt)
        return int(result.scalar_one())
