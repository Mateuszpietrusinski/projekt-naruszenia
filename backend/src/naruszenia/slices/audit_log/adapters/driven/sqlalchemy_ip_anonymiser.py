"""SQLAlchemy adapter that NULLs IP columns (PRD-035 strategy).

Two tables, two update statements. The dry-run paths run SELECT COUNT
statements against the same predicates so callers can preview without
mutating.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, cast

from sqlalchemy import and_, func, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.kernel.observability.models import audit_event_table
from naruszenia.slices.audit_log.adapters.driven._incident_table import (
    incident_table_proxy,
)

__all__ = ["SqlalchemyIpAnonymiser"]


@dataclass(frozen=True)
class SqlalchemyIpAnonymiser:
    """Concrete ``IpAnonymiser`` adapter.

    NULL strategy is irreversible: once an ``UPDATE ... SET actor_ip = NULL``
    statement commits there is no path to recover the original value, which
    is precisely what RODO Art. 4(5) requires for anonymisation (PRD-035).
    """

    session: AsyncSession

    async def anonymise_audit_events(self, older_than: datetime) -> int:
        """``UPDATE audit_event SET actor_ip = NULL WHERE occurred_at < :ot AND actor_ip IS NOT NULL``."""
        stmt = (
            update(audit_event_table)
            .where(
                and_(
                    audit_event_table.c.occurred_at < older_than,
                    audit_event_table.c.actor_ip.is_not(None),
                ),
            )
            .values(actor_ip=None)
        )
        result = await self.session.execute(stmt)
        return int(cast(CursorResult[Any], result).rowcount or 0)

    async def anonymise_incidents(self, older_than: datetime) -> int:
        """``UPDATE incident SET reporter_ip = NULL WHERE report_date < :ot AND reporter_ip IS NOT NULL``."""
        table = incident_table_proxy()
        stmt = (
            update(table)
            .where(
                and_(
                    table.c.report_date < older_than,
                    table.c.reporter_ip.is_not(None),
                ),
            )
            .values(reporter_ip=None)
        )
        result = await self.session.execute(stmt)
        return int(cast(CursorResult[Any], result).rowcount or 0)

    async def count_stale_audit_events(self, older_than: datetime) -> int:
        """Count audit_event rows older than ``older_than`` with a non-null ``actor_ip``."""
        stmt = (
            select(func.count())
            .select_from(audit_event_table)
            .where(
                and_(
                    audit_event_table.c.occurred_at < older_than,
                    audit_event_table.c.actor_ip.is_not(None),
                ),
            )
        )
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def count_stale_incidents(self, older_than: datetime) -> int:
        """Count incident rows older than ``older_than`` with a non-null ``reporter_ip``."""
        table = incident_table_proxy()
        stmt = (
            select(func.count())
            .select_from(table)
            .where(
                and_(
                    table.c.report_date < older_than,
                    table.c.reporter_ip.is_not(None),
                ),
            )
        )
        result = await self.session.execute(stmt)
        return int(result.scalar_one())
