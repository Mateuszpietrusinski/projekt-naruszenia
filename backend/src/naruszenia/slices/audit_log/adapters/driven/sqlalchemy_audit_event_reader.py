"""SQLAlchemy reader for the ``audit_event`` table.

Composed (no inheritance) — wraps an ``AsyncSession`` and runs
parameterised SELECT statements. Maps each row to a domain
:class:`AuditEventView`. No domain logic lives here.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import ColumnElement, and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.kernel.observability.models import audit_event_table
from naruszenia.slices.audit_log.domain.projections import AuditEventView
from naruszenia.slices.audit_log.domain.value_objects import AuditFilter

__all__ = ["SqlalchemyAuditEventReader"]


@dataclass(frozen=True)
class SqlalchemyAuditEventReader:
    """Concrete ``AuditEventReader`` backed by SQLAlchemy 2 async."""

    session: AsyncSession

    async def list(self, filter: AuditFilter) -> list[AuditEventView]:
        """Return matching audit_event rows ordered by ``occurred_at DESC``."""
        stmt = select(audit_event_table)
        clauses = _build_where_clauses(filter)
        if clauses:
            stmt = stmt.where(and_(*clauses))
        stmt = stmt.order_by(audit_event_table.c.occurred_at.desc())
        if filter.limit is not None:
            stmt = stmt.limit(filter.limit)
        if filter.offset is not None:
            stmt = stmt.offset(filter.offset)

        result = await self.session.execute(stmt)
        rows: list[AuditEventView] = []
        for row in result.mappings():
            rows.append(
                AuditEventView(
                    id=row["id"],
                    event_type=row["event_type"],
                    actor_id=row["actor_id"],
                    actor_ip=row["actor_ip"],
                    incident_id=row["incident_id"],
                    payload=row["payload"],
                    occurred_at=row["occurred_at"],
                ),
            )
        return rows

    async def count(self, filter: AuditFilter) -> int:
        """Return the total count of rows matching ``filter`` (ignoring pagination)."""
        stmt = select(func.count()).select_from(audit_event_table)
        clauses = _build_where_clauses(filter)
        if clauses:
            stmt = stmt.where(and_(*clauses))
        result = await self.session.execute(stmt)
        value = result.scalar_one()
        return int(value)


def _build_where_clauses(filter: AuditFilter) -> list[ColumnElement[Any]]:
    """Translate ``filter`` into SQLAlchemy WHERE column expressions."""
    clauses: list[ColumnElement[Any]] = []
    if filter.event_type is not None:
        clauses.append(audit_event_table.c.event_type == filter.event_type)
    if filter.incident_id is not None:
        clauses.append(audit_event_table.c.incident_id == filter.incident_id)
    if filter.actor_id is not None:
        clauses.append(audit_event_table.c.actor_id == filter.actor_id)
    if filter.date_from is not None:
        clauses.append(audit_event_table.c.occurred_at >= filter.date_from)
    if filter.date_to is not None:
        clauses.append(audit_event_table.c.occurred_at <= filter.date_to)
    return clauses
