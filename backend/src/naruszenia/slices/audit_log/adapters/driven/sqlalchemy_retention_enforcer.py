"""SQLAlchemy adapter that NULLs personal-data columns on stale incidents.

chore-quality-pass P1.5 / design §D4: the retention pass preserves the
``audit_event`` register so the diploma project remains compliant with
RODO Art. 33 ust. 5 (the breach register MUST outlive the personal data
it once contained). The new contract is: find stale incidents by
``report_date``, then for each one issue a single ``UPDATE`` that sets
every personal-data column to ``NULL``. No row is deleted.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.slices.audit_log.adapters.driven._incident_table import (
    incident_table_proxy,
)

__all__ = ["PERSONAL_DATA_COLUMNS", "SqlalchemyRetentionEnforcer"]


PERSONAL_DATA_COLUMNS: tuple[str, ...] = (
    "reporter_first_name",
    "reporter_last_name",
    "reporter_email",
    "reporter_phone",
    "incident_summary",
    "incident_description",
    "notification_delay_reason",
    "breach_cause_detail",
    "risk_justification",
    "consequences_description",
    "containment_measures",
    "remediation_measures",
    "communication_with_subjects",
    "subjects_notification_reason",
    "dpo_name",
    "dpo_email",
    "dpo_phone",
    "controller_contact_name",
    "controller_contact_email",
    "reporter_ip",
)
"""Canonical list of incident columns nulled by the retention pass.

Mirrors design.md §D4 verbatim. Any new personal-data column on
``incident`` MUST be added here in the same change that introduces it.
"""


@dataclass(frozen=True)
class SqlalchemyRetentionEnforcer:
    """Concrete ``RetentionEnforcer`` adapter — NULLs personal-data columns.

    Does NOT delete any ``audit_event`` or ``incident`` row. Audit timelines
    survive the retention pass intact (P1.5).
    """

    session: AsyncSession

    async def find_old_incident_ids(self, older_than: datetime) -> list[UUID]:
        """Return ``report_id`` of every incident whose ``report_date < older_than``."""
        table = incident_table_proxy()
        stmt = select(table.c.report_id).where(table.c.report_date < older_than)
        result = await self.session.execute(stmt)
        return [row[0] for row in result.all()]

    async def null_personal_data(self, incident_id: UUID) -> list[str]:
        """``UPDATE incident SET <each personal-data column> = NULL WHERE report_id = :id``."""
        table = incident_table_proxy()
        values: dict[str, Any] = dict.fromkeys(PERSONAL_DATA_COLUMNS, None)
        stmt = update(table).where(table.c.report_id == incident_id).values(**values)
        await self.session.execute(stmt)
        return list(PERSONAL_DATA_COLUMNS)
