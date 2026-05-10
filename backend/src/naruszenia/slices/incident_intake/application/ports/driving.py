"""Driving (inbound) ports for incident_intake.

The driving port is what the HTTP adapter calls. The :class:`NewIncidentRequest`
Protocol describes the shape the use case expects from any caller — the HTTP
adapter's Pydantic schema and in-test stubs both satisfy it structurally.
"""

from __future__ import annotations

from collections.abc import Awaitable
from dataclasses import dataclass
from datetime import date
from typing import Protocol

from naruszenia.kernel.shared_kernel.types import PublicId
from naruszenia.slices.incident_intake.domain.enums import (
    BreachCause,
    BreachType,
    DataCategory,
    DetectionSource,
    PersonCategory,
    PotentialConsequence,
    ReporterRole,
    ReportStatus,
    ReportType,
    RiskLevel,
)

__all__ = ["IncidentSubmitResult", "NewIncidentRequest", "SubmitIncident"]


class NewIncidentRequest(Protocol):
    """Structural shape of one incoming submission.

    The HTTP adapter's Pydantic schema satisfies this Protocol; in-test
    fakes do as well. Keeping this a Protocol (not a dataclass) keeps the
    domain free of Pydantic.
    """

    # Section A — only ``report_type`` is reporter-controlled
    report_type: ReportType

    # Section B
    reporter_anonymous: bool
    reporter_first_name: str | None
    reporter_last_name: str | None
    reporter_email: str | None
    reporter_phone: str | None
    reporter_role: ReporterRole | None
    reporter_ip: str | None

    # Section C
    org_name: str
    org_regon: str | None
    org_nip: str | None
    org_address: str | None
    org_has_dpo: bool
    dpo_name: str | None
    dpo_email: str | None
    dpo_phone: str | None
    controller_contact_name: str | None
    controller_contact_email: str | None

    # Section D
    incident_occurred_date: date
    incident_occurred_time: str | None
    incident_detected_date: date
    incident_detected_time: str | None
    incident_location_system: str
    incident_summary: str
    incident_description: str
    incident_detection_source: DetectionSource
    notification_delay_reason: str | None

    # Section E
    breach_type: list[BreachType]
    breach_cause: BreachCause
    breach_cause_detail: str | None
    malicious_intent: bool

    # Section F
    affected_person_categories: list[PersonCategory]
    affected_data_categories: list[DataCategory]
    special_categories_art9: bool
    affected_persons_count_estimate: str
    affected_records_count_estimate: str
    children_involved: bool
    data_encrypted: bool
    data_pseudonymised: bool

    # Section G
    risk_justification: str
    potential_consequences: list[PotentialConsequence]
    consequences_description: str
    subjects_notified: bool
    subjects_notification_reason: str | None

    # Section H
    containment_measures: str
    remediation_measures: str | None
    communication_with_subjects: str | None
    supervisory_authority_notified: bool
    supervisory_notification_date: date | None

    # Section J
    consent_data_processing: bool
    declaration_truthfulness: bool


@dataclass(frozen=True)
class IncidentSubmitResult:
    """Return value of the submit-incident use case.

    Carries the ``public_id`` (the only identifier exposed to the public),
    the lifecycle ``status`` set on creation, and the ENISA-derived
    ``computed_risk_level`` so the frontend can surface the suggestion
    immediately on the confirmation screen.
    """

    public_id: PublicId
    status: ReportStatus
    computed_risk_level: RiskLevel


class SubmitIncident(Protocol):
    """Driving port — async callable interface for submitting a breach report."""

    def __call__(self, request: NewIncidentRequest) -> Awaitable[IncidentSubmitResult]:
        """Run the submit-incident use case for one request and return the result."""
        ...
