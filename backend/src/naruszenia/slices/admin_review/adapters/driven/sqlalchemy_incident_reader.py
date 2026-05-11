"""SQLAlchemy implementation of :class:`IncidentReader`.

Builds parameterised ``SELECT`` queries against the shared ``incident_table``.
The list query honours every optional filter on :class:`ListFilter` and
returns ``(items, total)`` so the HTTP envelope can populate the pagination
metadata. The detail query returns ``None`` when the ``public_id`` does not
match any row; ``audit_timeline`` and ``notes`` are filled by the use case.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import asc, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.slices.admin_review.adapters.driven.models import incident_table
from naruszenia.slices.admin_review.domain.entities import (
    IncidentDetail,
    IncidentSummary,
)
from naruszenia.slices.admin_review.domain.value_objects import (
    IncidentStatus,
    ListFilter,
    Pagination,
    RiskLevel,
)

__all__ = ["SqlalchemyIncidentReader"]


@dataclass(frozen=True)
class SqlalchemyIncidentReader:
    """Reads :class:`IncidentSummary` and :class:`IncidentDetail` from the database.

    Composed (no inheritance). Holds an :class:`AsyncSession` bound to the
    request transaction and exposes the two read methods declared by the
    :class:`IncidentReader` Protocol.
    """

    session: AsyncSession

    async def list(
        self,
        filter: ListFilter,
        pagination: Pagination,
    ) -> tuple[list[IncidentSummary], int]:
        """Return ``(items, total)`` for the given filter and pagination."""
        base = select(incident_table)
        base = self._apply_filters(base, filter)
        base = self._apply_sort(base, filter)

        total_stmt = select(func.count()).select_from(base.subquery())
        total_result = await self.session.execute(total_stmt)
        total = int(total_result.scalar_one())

        paged = base.limit(pagination.limit).offset(pagination.offset)
        rows_result = await self.session.execute(paged)
        rows = rows_result.mappings().all()
        items = [_row_to_summary(dict(r)) for r in rows]
        return items, total

    async def get_by_public_id(self, public_id: str) -> IncidentDetail | None:
        """Return full detail or ``None`` if no row with that ``public_id``."""
        stmt = select(incident_table).where(incident_table.c.public_id == public_id)
        result = await self.session.execute(stmt)
        row = result.mappings().first()
        if row is None:
            return None
        return _row_to_detail(dict(row))

    @staticmethod
    def _apply_filters(stmt: Any, filter: ListFilter) -> Any:
        """Return ``stmt`` augmented with WHERE clauses for non-``None`` filters."""
        if filter.status is not None:
            stmt = stmt.where(incident_table.c.status == filter.status.value)
        if filter.risk_level is not None:
            stmt = stmt.where(incident_table.c.risk_level == filter.risk_level.value)
        if filter.date_from is not None:
            stmt = stmt.where(incident_table.c.report_date >= filter.date_from)
        if filter.date_to is not None:
            stmt = stmt.where(incident_table.c.report_date <= filter.date_to)
        if filter.reporter_email is not None:
            pattern = f"%{filter.reporter_email}%"
            stmt = stmt.where(incident_table.c.reporter_email.ilike(pattern))
        return stmt

    @staticmethod
    def _apply_sort(stmt: Any, filter: ListFilter) -> Any:
        """Return ``stmt`` with ORDER BY appended per the filter's sort fields."""
        column = (
            incident_table.c.status if filter.sort_by == "status" else incident_table.c.report_date
        )
        direction = asc if filter.sort_dir == "asc" else desc
        return stmt.order_by(direction(column))


def _row_to_summary(row: dict[str, Any]) -> IncidentSummary:
    """Map a result row dict to an :class:`IncidentSummary` value object."""
    return IncidentSummary(
        report_id=row["report_id"],
        public_id=row["public_id"],
        status=IncidentStatus(row["status"]),
        risk_level=RiskLevel(row["risk_level"]),
        report_date=row["report_date"],
        incident_occurred_date=row["incident_occurred_date"],
        reporter_email=row["reporter_email"],
        reporter_anonymous=row["reporter_anonymous"],
        org_name=row["org_name"],
        breach_type=list(row["breach_type"]),
        incident_summary=row["incident_summary"],
    )


def _row_to_detail(row: dict[str, Any]) -> IncidentDetail:
    """Map a result row dict to an :class:`IncidentDetail` value object."""
    return IncidentDetail(
        report_id=row["report_id"],
        public_id=row["public_id"],
        report_date=row["report_date"],
        report_type=row["report_type"],
        status=IncidentStatus(row["status"]),
        version=int(row["version"]),
        reporter_anonymous=row["reporter_anonymous"],
        reporter_first_name=row["reporter_first_name"],
        reporter_last_name=row["reporter_last_name"],
        reporter_email=row["reporter_email"],
        reporter_phone=row["reporter_phone"],
        reporter_role=row["reporter_role"],
        reporter_ip=str(row["reporter_ip"]) if row["reporter_ip"] is not None else None,
        org_name=row["org_name"],
        org_regon=row["org_regon"],
        org_nip=row["org_nip"],
        org_address=row["org_address"],
        org_has_dpo=row["org_has_dpo"],
        dpo_name=row["dpo_name"],
        dpo_email=row["dpo_email"],
        dpo_phone=row["dpo_phone"],
        controller_contact_name=row["controller_contact_name"],
        controller_contact_email=row["controller_contact_email"],
        incident_occurred_date=row["incident_occurred_date"],
        incident_occurred_time=row["incident_occurred_time"],
        incident_detected_date=row["incident_detected_date"],
        incident_detected_time=row["incident_detected_time"],
        incident_location_system=row["incident_location_system"],
        incident_summary=row["incident_summary"],
        incident_description=row["incident_description"],
        incident_detection_source=row["incident_detection_source"],
        notification_delay_reason=row["notification_delay_reason"],
        breach_type=list(row["breach_type"]),
        breach_cause=row["breach_cause"],
        breach_cause_detail=row["breach_cause_detail"],
        malicious_intent=row["malicious_intent"],
        affected_person_categories=list(row["affected_person_categories"]),
        affected_data_categories=list(row["affected_data_categories"]),
        special_categories_art9=row["special_categories_art9"],
        affected_persons_count_estimate=row["affected_persons_count_estimate"],
        affected_records_count_estimate=row["affected_records_count_estimate"],
        children_involved=row["children_involved"],
        data_encrypted=row["data_encrypted"],
        data_pseudonymised=row["data_pseudonymised"],
        risk_level=RiskLevel(row["risk_level"]),
        risk_justification=row["risk_justification"],
        potential_consequences=list(row["potential_consequences"]),
        consequences_description=row["consequences_description"],
        subjects_notified=row["subjects_notified"],
        subjects_notification_reason=row["subjects_notification_reason"],
        containment_measures=row["containment_measures"],
        remediation_measures=row["remediation_measures"],
        communication_with_subjects=row["communication_with_subjects"],
        supervisory_authority_notified=row["supervisory_authority_notified"],
        supervisory_notification_date=row["supervisory_notification_date"],
        consent_data_processing=row["consent_data_processing"],
        declaration_truthfulness=row["declaration_truthfulness"],
        declaration_date=row["declaration_date"],
        notes=[],
        audit_timeline=[],
    )
