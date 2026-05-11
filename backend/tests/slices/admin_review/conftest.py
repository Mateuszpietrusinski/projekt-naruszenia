"""Shared fixtures and fake adapters for admin-review unit tests."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime
from typing import Any

from naruszenia.kernel.observability.audit_event import AuditEntry
from naruszenia.kernel.shared_kernel.types import IncidentId
from naruszenia.slices.admin_review.domain.entities import (
    AuditEventSummary,
    IncidentDetail,
    IncidentSummary,
)
from naruszenia.slices.admin_review.domain.value_objects import (
    IncidentStatus,
    ListFilter,
    Pagination,
    RiskLevel,
)


def make_detail(
    public_id: str = "AHE-2026-001",
    status: IncidentStatus = IncidentStatus.SUBMITTED,
    risk_level: RiskLevel = RiskLevel.LOW,
    *,
    report_id: uuid.UUID | None = None,
    reporter_email: str | None = None,
    supervisory_authority_notified: bool = False,
    supervisory_notification_date: date | None = None,
    version: int = 1,
) -> IncidentDetail:
    rid = report_id or uuid.uuid4()
    return IncidentDetail(
        report_id=rid,
        public_id=public_id,
        report_date=datetime(2026, 5, 10, 12, 0, tzinfo=UTC),
        report_type="COMPLETE",
        status=status,
        version=version,
        reporter_anonymous=reporter_email is None,
        reporter_first_name=None,
        reporter_last_name=None,
        reporter_email=reporter_email,
        reporter_phone=None,
        reporter_role=None,
        reporter_ip=None,
        org_name="Acme",
        org_regon=None,
        org_nip=None,
        org_address=None,
        org_has_dpo=True,
        dpo_name="Jan",
        dpo_email="iod@example.com",
        dpo_phone=None,
        controller_contact_name=None,
        controller_contact_email=None,
        incident_occurred_date=date(2026, 5, 8),
        incident_occurred_time="10:00",
        incident_detected_date=date(2026, 5, 9),
        incident_detected_time="11:00",
        incident_location_system="CRM",
        incident_summary="Test",
        incident_description="Detail",
        incident_detection_source="INTERNAL_AUDIT",
        notification_delay_reason=None,
        breach_type=["CONFIDENTIALITY"],
        breach_cause="HUMAN_ERROR",
        breach_cause_detail=None,
        malicious_intent=False,
        affected_person_categories=["CUSTOMERS"],
        affected_data_categories=["CONTACT"],
        special_categories_art9=False,
        affected_persons_count_estimate="100",
        affected_records_count_estimate="120",
        children_involved=False,
        data_encrypted=False,
        data_pseudonymised=False,
        risk_level=risk_level,
        risk_justification="Standard",
        potential_consequences=["REPUTATIONAL_DAMAGE"],
        consequences_description="Spam.",
        subjects_notified=True,
        subjects_notification_reason=None,
        containment_measures="Patched.",
        remediation_measures=None,
        communication_with_subjects=None,
        supervisory_authority_notified=supervisory_authority_notified,
        supervisory_notification_date=supervisory_notification_date,
        consent_data_processing=True,
        declaration_truthfulness=True,
        declaration_date=datetime(2026, 5, 10, 12, 0, tzinfo=UTC),
        notes=[],
        audit_timeline=[],
    )


def detail_to_summary(detail: IncidentDetail) -> IncidentSummary:
    return IncidentSummary(
        report_id=detail.report_id,
        public_id=detail.public_id,
        status=detail.status,
        risk_level=detail.risk_level,
        report_date=detail.report_date,
        incident_occurred_date=detail.incident_occurred_date,
        reporter_email=detail.reporter_email,
        reporter_anonymous=detail.reporter_anonymous,
        org_name=detail.org_name,
        breach_type=detail.breach_type,
        incident_summary=detail.incident_summary,
    )


@dataclass
class FakeIncidentReader:
    by_public_id: dict[str, IncidentDetail] = field(default_factory=dict)
    list_filters: list[tuple[ListFilter, Pagination]] = field(default_factory=list)

    async def list(
        self,
        filter: ListFilter,
        pagination: Pagination,
    ) -> tuple[list[IncidentSummary], int]:
        self.list_filters.append((filter, pagination))
        items = [detail_to_summary(d) for d in self.by_public_id.values()]
        return items[pagination.offset : pagination.offset + pagination.limit], len(items)

    async def get_by_public_id(self, public_id: str) -> IncidentDetail | None:
        return self.by_public_id.get(public_id)


@dataclass
class FakeIncidentMutator:
    status_updates: list[tuple[uuid.UUID, IncidentStatus]] = field(default_factory=list)
    risk_updates: list[tuple[uuid.UUID, RiskLevel]] = field(default_factory=list)
    supervisory_updates: list[tuple[uuid.UUID, bool, date | None]] = field(default_factory=list)
    backing: dict[str, IncidentDetail] = field(default_factory=dict)
    # Test override: when set to a non-None integer, ``apply_patch_with_version_check``
    # behaves as if the row's actual version is this value (used to simulate
    # races and stale ETags without mutating the backing dict beforehand).
    forced_current_version: int | None = None

    async def update_status(
        self,
        report_id: uuid.UUID,
        new_status: IncidentStatus,
    ) -> None:
        self.status_updates.append((report_id, new_status))
        for pid, detail in list(self.backing.items()):
            if detail.report_id == report_id:
                self.backing[pid] = replace(detail, status=new_status)

    async def update_risk_level(
        self,
        report_id: uuid.UUID,
        risk_level: RiskLevel,
    ) -> None:
        self.risk_updates.append((report_id, risk_level))
        for pid, detail in list(self.backing.items()):
            if detail.report_id == report_id:
                self.backing[pid] = replace(detail, risk_level=risk_level)

    async def update_supervisory_fields(
        self,
        report_id: uuid.UUID,
        supervisory_authority_notified: bool,
        supervisory_notification_date: date | None,
    ) -> None:
        self.supervisory_updates.append(
            (report_id, supervisory_authority_notified, supervisory_notification_date)
        )
        for pid, detail in list(self.backing.items()):
            if detail.report_id == report_id:
                self.backing[pid] = replace(
                    detail,
                    supervisory_authority_notified=supervisory_authority_notified,
                    supervisory_notification_date=supervisory_notification_date,
                )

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
        """Apply combined PATCH conditionally on version; bump version on hit."""
        for pid, detail in list(self.backing.items()):
            if detail.report_id != report_id:
                continue
            current = (
                self.forced_current_version
                if self.forced_current_version is not None
                else detail.version
            )
            if current != expected_version:
                return 0
            updated = detail
            if status is not None:
                updated = replace(updated, status=status)
            if risk_level is not None:
                updated = replace(updated, risk_level=risk_level)
            if supervisory_authority_notified is not None:
                updated = replace(
                    updated,
                    supervisory_authority_notified=supervisory_authority_notified,
                    supervisory_notification_date=supervisory_notification_date,
                )
            updated = replace(updated, version=detail.version + 1)
            self.backing[pid] = updated
            return 1
        return 0


@dataclass
class FakeAuditEventReader:
    by_incident: dict[uuid.UUID, list[AuditEventSummary]] = field(default_factory=dict)

    async def list_for_incident(self, incident_id: uuid.UUID) -> list[AuditEventSummary]:
        return list(self.by_incident.get(incident_id, []))


@dataclass
class FakeAuditLog:
    appended: list[AuditEntry] = field(default_factory=list)

    async def append(self, entry: AuditEntry) -> None:
        self.appended.append(entry)


def make_summary_entry(
    incident_id: uuid.UUID,
    event_type: str = "INCIDENT_CREATED",
    *,
    payload: dict[str, Any] | None = None,
    when: datetime | None = None,
) -> AuditEventSummary:
    return AuditEventSummary(
        event_id=uuid.uuid4(),
        event_type=event_type,
        actor_id=None,
        actor_ip=None,
        incident_id=incident_id,
        created_at=when or datetime(2026, 5, 10, 12, 0, tzinfo=UTC),
        payload=payload or {},
    )


__all__ = [
    "FakeAuditEventReader",
    "FakeAuditLog",
    "FakeIncidentMutator",
    "FakeIncidentReader",
    "IncidentId",
    "detail_to_summary",
    "make_detail",
    "make_summary_entry",
]
