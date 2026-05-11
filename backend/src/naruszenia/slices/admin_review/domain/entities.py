"""Entity types for the admin-review slice.

``IncidentSummary`` is the lightweight list-view projection; ``IncidentDetail``
contains every form section plus derived ``notes`` and ``audit_timeline``
arrays; ``AuditEventSummary`` is the read projection of a single audit row;
``AdminNote`` is the tagged-union value carried in a PATCH request body.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from naruszenia.slices.admin_review.domain.value_objects import (
    IncidentStatus,
    RiskLevel,
)

__all__ = [
    "AdminNote",
    "AuditEventSummary",
    "IncidentDetail",
    "IncidentSummary",
]


@dataclass(frozen=True)
class AuditEventSummary:
    """Read projection of one ``audit_event`` row for the timeline view.

    ``actor_ip`` may be ``None`` when the event was written by a system job
    (e.g. IP anonymisation) or after the 72h anonymisation cutoff. ``payload``
    is the JSON dict stored verbatim at write time (deserialised here).
    """

    event_id: uuid.UUID
    event_type: str
    actor_id: uuid.UUID | None
    actor_ip: str | None
    incident_id: uuid.UUID | None
    created_at: datetime
    payload: dict[str, Any]


@dataclass(frozen=True)
class IncidentSummary:
    """Lightweight list-view projection of an incident.

    Contains only the fields required for the admin list page. The full form
    payload is in :class:`IncidentDetail`. ``reporter_email`` is ``None`` when
    the incident was submitted anonymously.
    """

    report_id: uuid.UUID
    public_id: str
    status: IncidentStatus
    risk_level: RiskLevel
    report_date: datetime
    incident_occurred_date: date
    reporter_email: str | None
    reporter_anonymous: bool
    org_name: str
    breach_type: list[str]
    incident_summary: str


@dataclass(frozen=True)
class IncidentDetail:
    """Full read projection of an incident for the admin detail view.

    Includes all form sections A-J plus two derived arrays:
    ``notes`` (text content of every ``NOTE_ADDED`` audit event, oldest-first)
    and ``audit_timeline`` (every audit event, oldest-first). Construction is
    the SQLAlchemy reader's job; the use case treats this as immutable data.
    """

    # Section A
    report_id: uuid.UUID
    public_id: str
    report_date: datetime
    report_type: str
    status: IncidentStatus
    version: int
    # Section B
    reporter_anonymous: bool
    reporter_first_name: str | None
    reporter_last_name: str | None
    reporter_email: str | None
    reporter_phone: str | None
    reporter_role: str | None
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
    incident_detection_source: str
    notification_delay_reason: str | None
    # Section E
    breach_type: list[str]
    breach_cause: str
    breach_cause_detail: str | None
    malicious_intent: bool
    # Section F
    affected_person_categories: list[str]
    affected_data_categories: list[str]
    special_categories_art9: bool
    affected_persons_count_estimate: str
    affected_records_count_estimate: str
    children_involved: bool
    data_encrypted: bool
    data_pseudonymised: bool
    # Section G
    risk_level: RiskLevel
    risk_justification: str
    potential_consequences: list[str]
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
    declaration_date: datetime
    # Derived
    notes: list[str]
    audit_timeline: list[AuditEventSummary]


@dataclass(frozen=True)
class AdminNote:
    """Tagged-union payload carried by ``PATCH /api/incidents/{public_id}``.

    Exactly which combination of fields is non-``None`` depends on what the
    admin is doing. The ``update_incident`` use case validates the invariant
    that at least one field differs from the stored value before mutating.
    """

    text: str | None = None
    status: IncidentStatus | None = None
    risk_level: RiskLevel | None = None
    supervisory_authority_notified: bool | None = None
    supervisory_notification_date: date | None = None
