"""SQLAlchemy implementation of :class:`IncidentMutator`.

Three single-purpose ``UPDATE`` methods. Each executes inside the caller's
open transaction; no commit happens here so the audit-log write and the
mutation are committed atomically by the surrounding use case.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date
from typing import Any, cast

from sqlalchemy import update
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.slices.admin_review.adapters.driven.models import incident_table
from naruszenia.slices.admin_review.domain.value_objects import (
    IncidentStatus,
    RiskLevel,
)

__all__ = ["SqlalchemyIncidentMutator"]


@dataclass(frozen=True)
class SqlalchemyIncidentMutator:
    """Issues UPDATE statements against the ``incident`` table.

    Composed; no inheritance. Each method is single-responsibility — the
    use case calls only the methods that correspond to fields actually
    changed in the PATCH body.
    """

    session: AsyncSession

    async def update_status(
        self,
        report_id: uuid.UUID,
        new_status: IncidentStatus,
    ) -> None:
        """Persist a new ``status`` value for the given incident."""
        stmt = (
            update(incident_table)
            .where(incident_table.c.report_id == report_id)
            .values(status=new_status.value)
        )
        await self.session.execute(stmt)

    async def update_risk_level(
        self,
        report_id: uuid.UUID,
        risk_level: RiskLevel,
    ) -> None:
        """Persist an admin ``risk_level`` override (PRD-012)."""
        stmt = (
            update(incident_table)
            .where(incident_table.c.report_id == report_id)
            .values(risk_level=risk_level.value)
        )
        await self.session.execute(stmt)

    async def update_supervisory_fields(
        self,
        report_id: uuid.UUID,
        supervisory_authority_notified: bool,
        supervisory_notification_date: date | None,
    ) -> None:
        """Persist supervisory-notification fields together (PRD-033)."""
        stmt = (
            update(incident_table)
            .where(incident_table.c.report_id == report_id)
            .values(
                supervisory_authority_notified=supervisory_authority_notified,
                supervisory_notification_date=supervisory_notification_date,
            )
        )
        await self.session.execute(stmt)

    async def apply_patch_with_version_check(
        self,
        report_id: uuid.UUID,
        expected_version: int,
        *,
        status: IncidentStatus | None,
        risk_level: RiskLevel | None,
        supervisory_authority_notified: bool | None,
        supervisory_notification_date: date | None,
    ) -> int:
        """Conditional combined UPDATE; returns the affected rowcount.

        Implements the optimistic-concurrency contract from
        chore-quality-pass P1.4: the row's ``version`` MUST equal
        ``expected_version`` for the UPDATE to take effect. On a match the
        row is mutated AND ``version`` is incremented by 1 atomically.
        """
        values: dict[str, Any] = {"version": incident_table.c.version + 1}
        if status is not None:
            values["status"] = status.value
        if risk_level is not None:
            values["risk_level"] = risk_level.value
        if supervisory_authority_notified is not None:
            values["supervisory_authority_notified"] = supervisory_authority_notified
            values["supervisory_notification_date"] = supervisory_notification_date
        stmt = (
            update(incident_table)
            .where(
                incident_table.c.report_id == report_id,
                incident_table.c.version == expected_version,
            )
            .values(**values)
        )
        result = await self.session.execute(stmt)
        return int(cast(CursorResult[Any], result).rowcount or 0)
