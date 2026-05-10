"""SQLAlchemy implementation of :class:`AuditEventReader`.

Reads the ``audit_event`` table for one incident, oldest-first. The kernel
audit log uses ``occurred_at`` as the timestamp column; ``actor_ip`` is a
string (after potential anonymisation).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import asc, select
from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.slices.admin_review.adapters.driven.models import audit_event_table
from naruszenia.slices.admin_review.domain.entities import AuditEventSummary

__all__ = ["SqlalchemyAuditEventReader"]


@dataclass(frozen=True)
class SqlalchemyAuditEventReader:
    """Reads audit events scoped to one incident, oldest-first.

    Composed; no inheritance. Returns :class:`AuditEventSummary` values
    consumed by the ``show_incident`` and ``show_audit`` use cases.
    """

    session: AsyncSession

    async def list_for_incident(
        self,
        incident_id: uuid.UUID,
    ) -> list[AuditEventSummary]:
        """Return all audit events for ``incident_id`` sorted ascending by time."""
        stmt = (
            select(audit_event_table)
            .where(audit_event_table.c.incident_id == incident_id)
            .order_by(asc(audit_event_table.c.occurred_at))
        )
        result = await self.session.execute(stmt)
        rows = result.mappings().all()
        return [_row_to_summary(dict(r)) for r in rows]


def _row_to_summary(row: dict[str, Any]) -> AuditEventSummary:
    """Map an ``audit_event`` row dict to an :class:`AuditEventSummary`."""
    return AuditEventSummary(
        event_id=row["id"],
        event_type=row["event_type"],
        actor_id=row["actor_id"],
        actor_ip=row["actor_ip"],
        incident_id=row["incident_id"],
        created_at=row["occurred_at"],
        payload=dict(row["payload"]) if row["payload"] is not None else {},
    )
