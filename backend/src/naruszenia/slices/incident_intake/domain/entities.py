"""Domain entities for the incident_intake slice.

The :class:`IncidentReport` frozen dataclass groups all form fields by section
A-H, J from ``docs/research/schema-formularza.md §1``. System-generated
fields (``report_id``, ``public_id``, ``report_date``, ``status``,
``declaration_date``) are set by the use case, not by the reporter.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from naruszenia.kernel.shared_kernel.types import IncidentId, PublicId, Timestamp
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

__all__ = ["IncidentReport"]


@dataclass(frozen=True)
class IncidentReport:
    """Immutable domain entity representing one breach report.

    Created by the ``submit_incident`` use case from a validated
    ``NewIncidentRequest``. Never modified in place — the review slice works
    with a mutable projection of the same database row.

    Field groupings mirror form sections A-H, J. See
    ``docs/research/schema-formularza.md §1`` for the source-of-truth schema
    and ``docs/research/regulacje.md §2`` for the legal mapping.
    """

    # Section A — System-generated identification
    report_id: IncidentId
    public_id: PublicId
    report_date: Timestamp
    report_type: ReportType
    status: ReportStatus

    # Section B — Reporter identity
    reporter_anonymous: bool
    reporter_first_name: str | None
    reporter_last_name: str | None
    reporter_email: str | None
    reporter_phone: str | None
    reporter_role: ReporterRole | None
    reporter_ip: str | None

    # Section C — Organisation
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

    # Section D — Incident description
    incident_occurred_date: date
    incident_occurred_time: str | None
    incident_detected_date: date
    incident_detected_time: str | None
    incident_location_system: str
    incident_summary: str
    incident_description: str
    incident_detection_source: DetectionSource
    notification_delay_reason: str | None

    # Section E — Breach classification
    breach_type: list[BreachType]
    breach_cause: BreachCause
    breach_cause_detail: str | None
    malicious_intent: bool

    # Section F — Data affected
    affected_person_categories: list[PersonCategory]
    affected_data_categories: list[DataCategory]
    special_categories_art9: bool
    affected_persons_count_estimate: str
    affected_records_count_estimate: str
    children_involved: bool
    data_encrypted: bool
    data_pseudonymised: bool

    # Section G — Risk and consequences
    risk_level: RiskLevel
    risk_justification: str
    potential_consequences: list[PotentialConsequence]
    consequences_description: str
    subjects_notified: bool
    subjects_notification_reason: str | None

    # Section H — Measures taken
    containment_measures: str
    remediation_measures: str | None
    communication_with_subjects: str | None
    supervisory_authority_notified: bool
    supervisory_notification_date: date | None

    # Section J — Consent and declarations
    consent_data_processing: bool
    declaration_truthfulness: bool
    declaration_date: Timestamp
