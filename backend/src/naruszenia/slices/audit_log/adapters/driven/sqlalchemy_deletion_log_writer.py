"""SQLAlchemy writer for ``archival_deletion_log``.

Append-only by construction — the adapter exposes ``record(...)`` and
nothing else. There is no public ``update`` or ``delete`` method, mirroring
the immutability requirement of PRD-025.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.slices.audit_log.adapters.driven.models import (
    archival_deletion_log_table,
)
from naruszenia.slices.audit_log.domain.value_objects import DeletionLogEntry

__all__ = ["SqlalchemyDeletionLogWriter"]


@dataclass(frozen=True)
class SqlalchemyDeletionLogWriter:
    """Concrete ``DeletionLogWriter`` adapter — INSERT only."""

    session: AsyncSession

    async def record(self, entry: DeletionLogEntry) -> None:
        """Persist ``entry`` to ``archival_deletion_log`` as a single new row."""
        stmt = archival_deletion_log_table.insert().values(
            id=uuid.uuid4(),
            deleted_count=entry.deleted_count,
            deleted_from=entry.deleted_from,
            deletion_date=entry.deletion_date,
            retention_period_days=entry.retention_period_days,
            executed_by=entry.executed_by,
        )
        await self.session.execute(stmt)
