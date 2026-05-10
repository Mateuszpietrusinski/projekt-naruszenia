"""Shared fixtures for incident_intake tests.

Provides a payload-builder helper that returns a fully-populated dataclass
satisfying the ``NewIncidentRequest`` Protocol. Individual tests override
fields via keyword arguments.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from typing import Any

import pytest

from naruszenia.slices.incident_intake.domain.enums import (
    BreachCause,
    BreachType,
    DataCategory,
    DetectionSource,
    PersonCategory,
    PotentialConsequence,
    ReporterRole,
    ReportType,
)


@dataclass
class FakeIncidentRequest:
    """In-test stub satisfying ``NewIncidentRequest`` structurally."""

    report_type: ReportType = ReportType.COMPLETE
    reporter_anonymous: bool = True
    reporter_first_name: str | None = None
    reporter_last_name: str | None = None
    reporter_email: str | None = None
    reporter_phone: str | None = None
    reporter_role: ReporterRole | None = None
    reporter_ip: str | None = "203.0.113.1"

    org_name: str = "Acme Sp. z o.o."
    org_regon: str | None = "012345678"
    org_nip: str | None = "1234567890"
    org_address: str | None = "ul. Testowa 1, 00-001 Warszawa"
    org_has_dpo: bool = True
    dpo_name: str | None = "Jan Inspektor"
    dpo_email: str | None = "iod@example.com"
    dpo_phone: str | None = "+48123456789"
    controller_contact_name: str | None = None
    controller_contact_email: str | None = None

    incident_occurred_date: date = date(2026, 5, 8)
    incident_occurred_time: str | None = "10:30"
    incident_detected_date: date = date(2026, 5, 9)
    incident_detected_time: str | None = "11:00"
    incident_location_system: str = "CRM database server"
    incident_summary: str = "Unauthorized access to customer records"
    incident_description: str = (
        "An unauthorized actor obtained read access to a subset of customer "
        "records via a misconfigured backup endpoint. The incident was "
        "detected during routine log review the following morning."
    )
    incident_detection_source: DetectionSource = DetectionSource.INTERNAL_AUDIT
    notification_delay_reason: str | None = None

    breach_type: list[BreachType] = None  # type: ignore[assignment]
    breach_cause: BreachCause = BreachCause.HUMAN_ERROR
    breach_cause_detail: str | None = None
    malicious_intent: bool = False

    affected_person_categories: list[PersonCategory] = None  # type: ignore[assignment]
    affected_data_categories: list[DataCategory] = None  # type: ignore[assignment]
    special_categories_art9: bool = False
    affected_persons_count_estimate: str = "120"
    affected_records_count_estimate: str = "150"
    children_involved: bool = False
    data_encrypted: bool = False
    data_pseudonymised: bool = False

    risk_justification: str = (
        "Contact data of ~120 customers exposed for under 24 hours; no evidence of "
        "exfiltration. Considered MEDIUM severity per ENISA bracket."
    )
    potential_consequences: list[PotentialConsequence] = None  # type: ignore[assignment]
    consequences_description: str = (
        "Possible spam targeting; no immediate financial or physical risk identified."
    )
    subjects_notified: bool = True
    subjects_notification_reason: str | None = None

    containment_measures: str = (
        "Backup endpoint reconfigured; access tokens rotated; affected logs "
        "preserved for forensic analysis."
    )
    remediation_measures: str | None = "Audit of all backup endpoints scheduled."
    communication_with_subjects: str | None = "Email notification within 72h."
    supervisory_authority_notified: bool = False
    supervisory_notification_date: date | None = None

    consent_data_processing: bool = True
    declaration_truthfulness: bool = True

    def __post_init__(self) -> None:
        """Populate the ``None`` defaults that have to be lists."""
        if self.breach_type is None:
            self.breach_type = [BreachType.CONFIDENTIALITY]
        if self.affected_person_categories is None:
            self.affected_person_categories = [PersonCategory.CUSTOMERS]
        if self.affected_data_categories is None:
            self.affected_data_categories = [DataCategory.CONTACT]
        if self.potential_consequences is None:
            self.potential_consequences = [PotentialConsequence.REPUTATIONAL_DAMAGE]


@pytest.fixture
def base_request() -> FakeIncidentRequest:
    """Return a fully populated valid request usable as a starting point."""
    return FakeIncidentRequest()


def fake_request(**overrides: Any) -> FakeIncidentRequest:
    """Build a stub request with the supplied overrides applied."""
    return replace(FakeIncidentRequest(), **overrides)


@pytest.fixture
def now_utc() -> datetime:
    """Return a fixed UTC instant used by deterministic clock fixtures."""
    return datetime(2026, 5, 10, 12, 0, 0, tzinfo=UTC)
