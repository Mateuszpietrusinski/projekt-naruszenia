"""Domain unit tests for ``IncidentReport``."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import UTC, date, datetime
from typing import cast
from uuid import uuid4

import pytest

from naruszenia.kernel.shared_kernel.types import IncidentId, PublicId, Timestamp
from naruszenia.slices.incident_intake.domain.entities import IncidentReport
from naruszenia.slices.incident_intake.domain.enums import (
    BreachCause,
    BreachType,
    DataCategory,
    DetectionSource,
    PersonCategory,
    PotentialConsequence,
    ReportStatus,
    ReportType,
    RiskLevel,
)


def _build_minimal_report() -> IncidentReport:
    now = cast(Timestamp, datetime(2026, 5, 10, 12, 0, 0, tzinfo=UTC))
    return IncidentReport(
        report_id=cast(IncidentId, uuid4()),
        public_id=cast(PublicId, "AHE-2026-001"),
        report_date=now,
        report_type=ReportType.COMPLETE,
        status=ReportStatus.SUBMITTED,
        reporter_anonymous=True,
        reporter_first_name=None,
        reporter_last_name=None,
        reporter_email=None,
        reporter_phone=None,
        reporter_role=None,
        reporter_ip="203.0.113.1",
        org_name="Acme",
        org_regon=None,
        org_nip=None,
        org_address=None,
        org_has_dpo=False,
        dpo_name=None,
        dpo_email=None,
        dpo_phone=None,
        controller_contact_name="Anna",
        controller_contact_email="anna@example.com",
        incident_occurred_date=date(2026, 5, 8),
        incident_occurred_time=None,
        incident_detected_date=date(2026, 5, 9),
        incident_detected_time=None,
        incident_location_system="Server",
        incident_summary="Short summary about an incident incident",
        incident_description="A detailed-enough narrative covering the incident in detail.",
        incident_detection_source=DetectionSource.INTERNAL_AUDIT,
        notification_delay_reason=None,
        breach_type=[BreachType.CONFIDENTIALITY],
        breach_cause=BreachCause.HUMAN_ERROR,
        breach_cause_detail=None,
        malicious_intent=False,
        affected_person_categories=[PersonCategory.CUSTOMERS],
        affected_data_categories=[DataCategory.CONTACT],
        special_categories_art9=False,
        affected_persons_count_estimate="42",
        affected_records_count_estimate="50",
        children_involved=False,
        data_encrypted=False,
        data_pseudonymised=False,
        risk_level=RiskLevel.LOW,
        risk_justification="Low impact justification " * 3,
        potential_consequences=[PotentialConsequence.REPUTATIONAL_DAMAGE],
        consequences_description="Possible reputational damage to brand.",
        subjects_notified=True,
        subjects_notification_reason=None,
        containment_measures="Tokens rotated and endpoint reconfigured immediately.",
        remediation_measures=None,
        communication_with_subjects=None,
        supervisory_authority_notified=False,
        supervisory_notification_date=None,
        consent_data_processing=True,
        declaration_truthfulness=True,
        declaration_date=now,
    )


def test_incident_report_is_frozen() -> None:
    report = _build_minimal_report()
    with pytest.raises(FrozenInstanceError):
        report.status = ReportStatus.IN_REVIEW  # type: ignore[misc]


def test_incident_report_accepts_all_enum_values() -> None:
    report = _build_minimal_report()
    assert report.status is ReportStatus.SUBMITTED
    assert report.report_type is ReportType.COMPLETE
    assert report.breach_cause is BreachCause.HUMAN_ERROR
    assert BreachType.CONFIDENTIALITY in report.breach_type


def test_public_id_format() -> None:
    report = _build_minimal_report()
    assert report.public_id.startswith("AHE-2026-")
