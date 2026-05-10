"""Pydantic request/response schemas for the incident-intake HTTP boundary.

The schemas mirror :class:`IncidentReport` minus the system-generated fields
(``report_id``, ``public_id``, ``report_date``, ``status``,
``declaration_date``) and minus ``reporter_ip`` (which is taken server-side
from the HTTP request context, never from the client payload — OWASP A05).

``extra="forbid"`` rejects any unknown field, preventing mass assignment.
"""

from __future__ import annotations

import re
from datetime import date

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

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

__all__ = ["IncidentCreateRequest", "SubmitIncidentResponse"]


_HHMM_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_COUNT_RE = re.compile(r"^\d+$|^nieznana$")


class IncidentCreateRequest(BaseModel):
    """Request body for ``POST /api/incidents``.

    Pydantic v2 model with ``extra="forbid"`` so any field outside this set
    is rejected with HTTP 422 — defence against mass-assignment attempts that
    target system-generated columns like ``status`` or ``report_id``.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    report_type: ReportType = ReportType.COMPLETE

    reporter_anonymous: bool
    reporter_first_name: str | None = Field(default=None, max_length=100)
    reporter_last_name: str | None = Field(default=None, max_length=100)
    reporter_email: EmailStr | None = None
    reporter_phone: str | None = Field(default=None, max_length=30)
    reporter_role: ReporterRole | None = None

    org_name: str = Field(max_length=250)
    org_regon: str | None = Field(default=None, max_length=14)
    org_nip: str | None = Field(default=None, max_length=10)
    org_address: str | None = Field(default=None, max_length=300)
    org_has_dpo: bool
    dpo_name: str | None = Field(default=None, max_length=150)
    dpo_email: EmailStr | None = None
    dpo_phone: str | None = Field(default=None, max_length=30)
    controller_contact_name: str | None = Field(default=None, max_length=150)
    controller_contact_email: EmailStr | None = None

    incident_occurred_date: date
    incident_occurred_time: str | None = None
    incident_detected_date: date
    incident_detected_time: str | None = None
    incident_location_system: str = Field(max_length=200)
    incident_summary: str = Field(min_length=20, max_length=300)
    incident_description: str = Field(min_length=50, max_length=4000)
    incident_detection_source: DetectionSource
    notification_delay_reason: str | None = Field(default=None, max_length=1000)

    breach_type: list[BreachType] = Field(min_length=1)
    breach_cause: BreachCause
    breach_cause_detail: str | None = Field(default=None, max_length=1000)
    malicious_intent: bool

    affected_person_categories: list[PersonCategory] = Field(min_length=1)
    affected_data_categories: list[DataCategory] = Field(min_length=1)
    special_categories_art9: bool
    affected_persons_count_estimate: str
    affected_records_count_estimate: str
    children_involved: bool
    data_encrypted: bool
    data_pseudonymised: bool

    risk_justification: str = Field(min_length=30, max_length=2000)
    potential_consequences: list[PotentialConsequence] = Field(min_length=1)
    consequences_description: str = Field(min_length=20, max_length=2000)
    subjects_notified: bool
    subjects_notification_reason: str | None = Field(default=None, max_length=1000)

    containment_measures: str = Field(min_length=20, max_length=3000)
    remediation_measures: str | None = Field(default=None, max_length=3000)
    communication_with_subjects: str | None = Field(default=None, max_length=2000)
    supervisory_authority_notified: bool
    supervisory_notification_date: date | None = None

    consent_data_processing: bool
    declaration_truthfulness: bool

    @field_validator("incident_occurred_time", "incident_detected_time")
    @classmethod
    def _validate_hhmm(cls, value: str | None) -> str | None:
        """Ensure HH:MM time fields match the canonical 24-hour pattern."""
        if value is None:
            return None
        if not _HHMM_RE.match(value):
            raise ValueError("Time must match HH:MM (24-hour format)")
        return value

    @field_validator("affected_persons_count_estimate", "affected_records_count_estimate")
    @classmethod
    def _validate_count(cls, value: str) -> str:
        """Ensure count fields are either a non-negative integer or 'nieznana'."""
        if not _COUNT_RE.match(value):
            raise ValueError("Value must be a non-negative integer or 'nieznana'")
        return value

    @field_validator("consent_data_processing")
    @classmethod
    def _consent_must_be_true(cls, value: bool) -> bool:
        """Reject the submission when the GDPR consent box is unchecked."""
        if not value:
            raise ValueError("consent_data_processing must be true to submit")
        return value

    @field_validator("declaration_truthfulness")
    @classmethod
    def _declaration_must_be_true(cls, value: bool) -> bool:
        """Reject the submission when the truthfulness declaration is unchecked."""
        if not value:
            raise ValueError("declaration_truthfulness must be true to submit")
        return value


class SubmitIncidentResponse(BaseModel):
    """Response body for a successful submission.

    Carries only the ``public_id`` (never the internal UUID), the lifecycle
    ``status`` and the ENISA-derived ``computed_risk_level`` so the
    confirmation page can give the reporter immediate severity feedback.
    """

    model_config = ConfigDict(extra="forbid")

    public_id: str
    status: str
    computed_risk_level: str
