"""Pydantic request/response schemas for the admin-review HTTP API.

All models use ``extra="forbid"`` so PATCH bodies with extra fields return
HTTP 422 — closes the mass-assignment vector flagged by the OWASP A04 review.
The detail schema is built dynamically from the domain entity via
``model_validate(asdict(detail))``.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from naruszenia.slices.admin_review.domain.value_objects import (
    IncidentStatus,
    RiskLevel,
)

__all__ = [
    "AuditEventSchema",
    "AuditTimelineResponse",
    "IncidentDetailSchema",
    "IncidentListResponse",
    "IncidentSummarySchema",
    "PatchIncidentRequest",
]


class IncidentSummarySchema(BaseModel):
    """Wire shape for one row in the list response."""

    model_config = ConfigDict(extra="forbid")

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


class AuditEventSchema(BaseModel):
    """Wire shape for one row in an audit timeline response."""

    model_config = ConfigDict(extra="forbid")

    event_id: uuid.UUID
    event_type: str
    actor_id: uuid.UUID | None
    actor_ip: str | None
    incident_id: uuid.UUID | None
    created_at: datetime
    payload: dict[str, Any]


class IncidentDetailSchema(BaseModel):
    """Wire shape for the full incident detail response."""

    model_config = ConfigDict(extra="forbid")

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
    audit_timeline: list[AuditEventSchema]


class IncidentListResponse(BaseModel):
    """Paginated envelope for ``GET /api/incidents``."""

    model_config = ConfigDict(extra="forbid")

    items: list[IncidentSummarySchema]
    total: int
    returned: int
    offset: int


class AuditTimelineResponse(BaseModel):
    """Envelope for ``GET /api/incidents/{public_id}/audit``."""

    model_config = ConfigDict(extra="forbid")

    items: list[AuditEventSchema]


class PatchIncidentRequest(BaseModel):
    """Body of ``PATCH /api/incidents/{public_id}``.

    All fields are optional individually; at least one must be present for the
    request to mutate state. ``extra="forbid"`` rejects unknown fields so a
    reporter cannot, e.g., tamper with ``reporter_email`` via this endpoint.
    """

    model_config = ConfigDict(extra="forbid")

    status: IncidentStatus | None = None
    internal_note: str | None = Field(default=None, max_length=2000)
    risk_level: RiskLevel | None = None
    supervisory_authority_notified: bool | None = None
    supervisory_notification_date: date | None = None
