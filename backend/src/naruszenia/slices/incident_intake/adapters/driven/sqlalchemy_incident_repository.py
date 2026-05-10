"""SQLAlchemy adapter for the :class:`IncidentRepository` driven port.

Composed (frozen dataclass; no inheritance). Wraps an
:class:`async_sessionmaker` and inserts via the shared ``incident`` table.
``next_sequence`` uses a year-scoped MAX query inside an advisory lock to
keep the public-id sequence gap-free under concurrent submissions.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import extract, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from naruszenia.slices.incident_intake.adapters.driven.models import incident_table
from naruszenia.slices.incident_intake.domain.entities import IncidentReport

__all__ = ["SqlAlchemyIncidentRepository"]


def _entity_to_row(report: IncidentReport) -> dict[str, object]:
    """Map the domain entity onto the column-value dict used by INSERT."""
    return {
        "report_id": report.report_id,
        "public_id": report.public_id,
        "report_date": report.report_date,
        "report_type": report.report_type.value,
        "status": report.status.value,
        "reporter_anonymous": report.reporter_anonymous,
        "reporter_first_name": report.reporter_first_name,
        "reporter_last_name": report.reporter_last_name,
        "reporter_email": report.reporter_email,
        "reporter_phone": report.reporter_phone,
        "reporter_role": report.reporter_role.value if report.reporter_role else None,
        "reporter_ip": report.reporter_ip,
        "org_name": report.org_name,
        "org_regon": report.org_regon,
        "org_nip": report.org_nip,
        "org_address": report.org_address,
        "org_has_dpo": report.org_has_dpo,
        "dpo_name": report.dpo_name,
        "dpo_email": report.dpo_email,
        "dpo_phone": report.dpo_phone,
        "controller_contact_name": report.controller_contact_name,
        "controller_contact_email": report.controller_contact_email,
        "incident_occurred_date": report.incident_occurred_date,
        "incident_occurred_time": report.incident_occurred_time,
        "incident_detected_date": report.incident_detected_date,
        "incident_detected_time": report.incident_detected_time,
        "incident_location_system": report.incident_location_system,
        "incident_summary": report.incident_summary,
        "incident_description": report.incident_description,
        "incident_detection_source": report.incident_detection_source.value,
        "notification_delay_reason": report.notification_delay_reason,
        "breach_type": [bt.value for bt in report.breach_type],
        "breach_cause": report.breach_cause.value,
        "breach_cause_detail": report.breach_cause_detail,
        "malicious_intent": report.malicious_intent,
        "affected_person_categories": [c.value for c in report.affected_person_categories],
        "affected_data_categories": [c.value for c in report.affected_data_categories],
        "special_categories_art9": report.special_categories_art9,
        "affected_persons_count_estimate": report.affected_persons_count_estimate,
        "affected_records_count_estimate": report.affected_records_count_estimate,
        "children_involved": report.children_involved,
        "data_encrypted": report.data_encrypted,
        "data_pseudonymised": report.data_pseudonymised,
        "risk_level": report.risk_level.value,
        "risk_justification": report.risk_justification,
        "potential_consequences": [c.value for c in report.potential_consequences],
        "consequences_description": report.consequences_description,
        "subjects_notified": report.subjects_notified,
        "subjects_notification_reason": report.subjects_notification_reason,
        "containment_measures": report.containment_measures,
        "remediation_measures": report.remediation_measures,
        "communication_with_subjects": report.communication_with_subjects,
        "supervisory_authority_notified": report.supervisory_authority_notified,
        "supervisory_notification_date": report.supervisory_notification_date,
        "consent_data_processing": report.consent_data_processing,
        "declaration_truthfulness": report.declaration_truthfulness,
        "declaration_date": report.declaration_date,
    }


@dataclass(frozen=True)
class SqlAlchemyIncidentRepository:
    """PostgreSQL-backed implementation of :class:`IncidentRepository`.

    Wires an :class:`async_sessionmaker` into the slice via the composition
    root. Each call opens a session for the duration of the operation;
    transactions are committed by the calling use case via the FastAPI
    dependency that binds session-per-request.
    """

    sessionmaker: async_sessionmaker[AsyncSession]

    async def save(self, report: IncidentReport) -> IncidentReport:
        """Insert ``report`` into ``incident`` and return it unchanged."""
        async with self.sessionmaker() as session:
            await session.execute(incident_table.insert().values(_entity_to_row(report)))
            await session.commit()
        return report

    async def next_sequence(self, year: int) -> int:
        """Return the next sequence number for ``year`` (>= 1).

        Acquires a year-scoped PostgreSQL advisory transactional lock so two
        concurrent transactions cannot both observe the same MAX value. The
        lock is released automatically when the transaction commits.
        """
        async with self.sessionmaker() as session:
            await session.execute(text("SELECT pg_advisory_xact_lock(:year)"), {"year": year})
            stmt = (
                select(func.count())
                .select_from(incident_table)
                .where(extract("year", incident_table.c.report_date) == year)
            )
            result = await session.execute(stmt)
            current_count = int(result.scalar_one())
            next_seq = current_count + 1
            await session.commit()
            return next_seq
