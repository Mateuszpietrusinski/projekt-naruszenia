# Design: slice-incident-intake

Sources: `docs/research/schema-formularza.md`, `docs/research/regulacje.md`, `docs/architecture.md`, `docs/conventions.md`.

---

## Domain model

### Enums

All enum values are taken verbatim from `docs/research/schema-formularza.md §2`.

```python
# backend/src/naruszenia/slices/incident_intake/domain/enums.py

from enum import StrEnum


class ReportType(StrEnum):
    """Submission mode — mirrors UODO portal field 1.A and CNIL staged-submission model."""
    PRELIMINARY = "PRELIMINARY"      # Wstępne — risk of exceeding 72h
    COMPLETE = "COMPLETE"            # Kompletne — full picture
    SUPPLEMENTARY = "SUPPLEMENTARY" # Uzupełniające — follow-up information


class ReportStatus(StrEnum):
    """Lifecycle status — set by system on create; changed by admin in review slice."""
    SUBMITTED = "SUBMITTED"
    IN_REVIEW = "IN_REVIEW"
    PENDING_INFO = "PENDING_INFO"
    ESCALATED_UODO = "ESCALATED_UODO"
    CLOSED_NO_BREACH = "CLOSED_NO_BREACH"
    CLOSED_RESOLVED = "CLOSED_RESOLVED"
    ARCHIVED = "ARCHIVED"


class ReporterRole(StrEnum):
    """Organisational role of the person submitting the report."""
    EMPLOYEE = "EMPLOYEE"
    MANAGER = "MANAGER"
    IT_STAFF = "IT_STAFF"
    DPO = "DPO"
    EXTERNAL_USER = "EXTERNAL_USER"
    CONTRACTOR = "CONTRACTOR"
    CUSTOMER = "CUSTOMER"
    OTHER = "OTHER"


class BreachType(StrEnum):
    """CIA-triad breach classification per ENISA Severity Methodology."""
    CONFIDENTIALITY = "CONFIDENTIALITY"
    INTEGRITY = "INTEGRITY"
    AVAILABILITY = "AVAILABILITY"


class BreachCause(StrEnum):
    """Root cause taxonomy derived from NIST SP 800-61r2 + ENISA."""
    MALICIOUS_EXTERNAL = "MALICIOUS_EXTERNAL"
    MALICIOUS_INTERNAL = "MALICIOUS_INTERNAL"
    HUMAN_ERROR = "HUMAN_ERROR"
    SYSTEM_FAILURE = "SYSTEM_FAILURE"
    PHYSICAL_LOSS = "PHYSICAL_LOSS"
    INADEQUATE_DISPOSAL = "INADEQUATE_DISPOSAL"
    THIRD_PARTY = "THIRD_PARTY"
    OTHER = "OTHER"


class DetectionSource(StrEnum):
    """How the breach was first discovered."""
    INTERNAL_AUDIT = "INTERNAL_AUDIT"
    SECURITY_SYSTEM = "SECURITY_SYSTEM"
    EMPLOYEE_REPORT = "EMPLOYEE_REPORT"
    CUSTOMER_REPORT = "CUSTOMER_REPORT"
    EXTERNAL_RESEARCHER = "EXTERNAL_RESEARCHER"
    THIRD_PARTY_NOTIFICATION = "THIRD_PARTY_NOTIFICATION"
    SUPERVISORY_AUTHORITY = "SUPERVISORY_AUTHORITY"
    MEDIA = "MEDIA"
    OTHER = "OTHER"


class PersonCategory(StrEnum):
    """Categories of natural persons whose data is affected."""
    EMPLOYEES = "EMPLOYEES"
    CUSTOMERS = "CUSTOMERS"
    PATIENTS = "PATIENTS"
    STUDENTS = "STUDENTS"
    CHILDREN = "CHILDREN"
    PUBLIC = "PUBLIC"
    OTHER = "OTHER"


class DataCategory(StrEnum):
    """Categories of personal data affected — includes Art. 9 special categories."""
    IDENTIFICATION = "IDENTIFICATION"
    CONTACT = "CONTACT"
    FINANCIAL = "FINANCIAL"
    LOCATION = "LOCATION"
    BEHAVIORAL = "BEHAVIORAL"
    HEALTH = "HEALTH"                # Art. 9 RODO
    GENETIC = "GENETIC"              # Art. 9 RODO
    BIOMETRIC = "BIOMETRIC"          # Art. 9 RODO
    RACIAL_ETHNIC = "RACIAL_ETHNIC"  # Art. 9 RODO
    POLITICAL = "POLITICAL"          # Art. 9 RODO
    RELIGIOUS = "RELIGIOUS"          # Art. 9 RODO
    TRADE_UNION = "TRADE_UNION"      # Art. 9 RODO
    SEXUAL = "SEXUAL"                # Art. 9 RODO
    JUDICIAL = "JUDICIAL"            # Art. 10 RODO
    CREDENTIALS = "CREDENTIALS"
    OTHER = "OTHER"


class RiskLevel(StrEnum):
    """ENISA Severity = DPC × EI × CB score brackets."""
    LOW = "LOW"            # score < 2
    MEDIUM = "MEDIUM"      # 2 <= score <= 3
    HIGH = "HIGH"          # 3 < score <= 4
    VERY_HIGH = "VERY_HIGH"  # score > 4


class PotentialConsequence(StrEnum):
    """Possible harms to data subjects — enumerated per EDPB Guidelines 9/2022."""
    DISCRIMINATION = "DISCRIMINATION"
    IDENTITY_THEFT = "IDENTITY_THEFT"
    FINANCIAL_LOSS = "FINANCIAL_LOSS"
    REPUTATIONAL_DAMAGE = "REPUTATIONAL_DAMAGE"
    LOSS_OF_CONFIDENTIALITY = "LOSS_OF_CONFIDENTIALITY"
    SOCIAL_DISADVANTAGE = "SOCIAL_DISADVANTAGE"
    PHYSICAL_HARM = "PHYSICAL_HARM"
    PSYCHOLOGICAL_HARM = "PSYCHOLOGICAL_HARM"
    LOSS_OF_CONTROL = "LOSS_OF_CONTROL"
    OTHER = "OTHER"
```

### `IncidentReport` (frozen dataclass — domain entity)

```python
# backend/src/naruszenia/slices/incident_intake/domain/entities.py

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from ipaddress import IPv4Address, IPv6Address
from uuid import UUID

from naruszenia.kernel.shared_kernel.types import IncidentId, PublicId, Timestamp

from naruszenia.slices.incident_intake.domain.enums import (
    BreachCause,
    BreachType,
    DataCategory,
    DetectionSource,
    PersonCategory,
    PotentialConsequence,
    ReportStatus,
    ReportType,
    ReporterRole,
    RiskLevel,
)


@dataclass(frozen=True)
class IncidentReport:
    """Immutable domain entity representing one breach report.

    Created by the ``submit_incident`` use case from a validated
    ``NewIncidentRequest``. Never modified in place — the review slice
    works with a mutable projection of the same database row.

    Field groupings mirror form sections A-H, J from
    ``docs/research/schema-formularza.md §1``.
    """

    # --- Section A: System-generated identification ---
    report_id: IncidentId
    """Internal UUID. Never exposed in the public response."""
    public_id: PublicId
    """Human-readable identifier: AHE-<year>-<seq:03d>. Returned in 201."""
    report_date: Timestamp
    """UTC timestamp when the server processed the submission."""
    report_type: ReportType
    """Submission mode: PRELIMINARY / COMPLETE / SUPPLEMENTARY."""
    status: ReportStatus
    """Always SUBMITTED on creation; changed by admin review slice."""

    # --- Section B: Reporter identity ---
    reporter_anonymous: bool
    """True when the reporter chose to remain anonymous."""
    reporter_first_name: str | None
    """Null when reporter_anonymous=True."""
    reporter_last_name: str | None
    """Null when reporter_anonymous=True."""
    reporter_email: str | None
    """Null when reporter_anonymous=True. Used for PRD-006 email confirmation."""
    reporter_phone: str | None
    """Optional even for identified reporters."""
    reporter_role: ReporterRole | None
    """Null when reporter_anonymous=True."""
    reporter_ip: str | None
    """Source IP stored on submit; nulled by scheduler after 72h (PRD-016)."""

    # --- Section C: Organisation ---
    org_name: str
    """Full legal name of the data controller organisation."""
    org_regon: str | None
    """9- or 14-digit REGON. Optional."""
    org_nip: str | None
    """10-digit NIP. Optional."""
    org_address: str | None
    """Postal address of the organisation's registered office. Optional."""
    org_has_dpo: bool
    """Whether the organisation has a designated DPO (Art. 37 RODO)."""
    dpo_name: str | None
    """Required when org_has_dpo=True."""
    dpo_email: str | None
    """Required when org_has_dpo=True."""
    dpo_phone: str | None
    """Optional even when DPO exists."""
    controller_contact_name: str | None
    """Required when org_has_dpo=False — alternative Art. 33(3)(b) contact."""
    controller_contact_email: str | None
    """Required when org_has_dpo=False."""

    # --- Section D: Incident description ---
    incident_occurred_date: date
    """Date when the breach started (or estimated). Must not be in the future."""
    incident_occurred_time: str | None
    """HH:MM if known."""
    incident_detected_date: date
    """Date the organisation became aware of the breach. >= incident_occurred_date."""
    incident_detected_time: str | None
    """HH:MM if known."""
    incident_location_system: str
    """System or physical location where the breach occurred."""
    incident_summary: str
    """Short title (20–300 chars). Used as the list-view headline in admin panel."""
    incident_description: str
    """Detailed narrative (50–4000 chars). Covers Art. 33(3)(a) narrative requirement."""
    incident_detection_source: DetectionSource
    """How the breach was first discovered."""
    notification_delay_reason: str | None
    """Mandatory when report_date - incident_detected_date > 72h (Art. 33(1) RODO)."""

    # --- Section E: Breach classification ---
    breach_type: list[BreachType]
    """One or more CIA-triad categories. Stored as ARRAY in PostgreSQL."""
    breach_cause: BreachCause
    """Root cause category."""
    breach_cause_detail: str | None
    """Required when breach_cause=OTHER."""
    malicious_intent: bool
    """Whether the breach was a deliberate act — ENISA scoring factor."""

    # --- Section F: Data affected ---
    affected_person_categories: list[PersonCategory]
    """At least one category required."""
    affected_data_categories: list[DataCategory]
    """At least one category required. Drives ENISA DPC score."""
    special_categories_art9: bool
    """True if any Art. 9 special category data is involved."""
    affected_persons_count_estimate: str
    """Integer >= 0 or the string 'nieznana'. Stored as TEXT for flexibility."""
    affected_records_count_estimate: str
    """Integer >= 0 or the string 'nieznana'. Stored as TEXT."""
    children_involved: bool
    """ENISA risk-raising factor: presence of minors among data subjects."""
    data_encrypted: bool
    """Whether breached data was encrypted — can lower effective risk (ENISA CB factor)."""
    data_pseudonymised: bool
    """Whether breached data was pseudonymised."""

    # --- Section G: Risk and consequences ---
    risk_level: RiskLevel
    """Computed by compute_risk_score(); reporter can override with justification."""
    risk_justification: str
    """30–2000 chars. Reporter describes their ENISA DPC × EI × CB reasoning."""
    potential_consequences: list[PotentialConsequence]
    """At least one item. Art. 33(3)(c) obligation."""
    consequences_description: str
    """20–2000 chars narrative of consequences. Art. 33(3)(c)."""
    subjects_notified: bool
    """Whether data subjects have been or will be notified (Art. 34 RODO)."""
    subjects_notification_reason: str | None
    """Required when subjects_notified=False — justification for omission."""

    # --- Section H: Measures taken ---
    containment_measures: str
    """20–3000 chars. Immediate response steps. Art. 33(3)(d)."""
    remediation_measures: str | None
    """Planned long-term remediation. Optional."""
    communication_with_subjects: str | None
    """Description of communication to affected persons. Optional."""
    supervisory_authority_notified: bool
    """Whether UODO has been or will be notified."""
    supervisory_notification_date: date | None
    """Required when supervisory_authority_notified=True."""

    # --- Section J: Consent and declarations ---
    consent_data_processing: bool
    """Must be True — GDPR Art. 6(1)(a) consent for processing reporter's data."""
    declaration_truthfulness: bool
    """Must be True — reporter certifies accuracy."""
    declaration_date: Timestamp
    """Server-set timestamp = report_date."""
```

### Pure domain function: `compute_risk_score`

```python
# backend/src/naruszenia/slices/incident_intake/domain/risk_score.py

from naruszenia.slices.incident_intake.domain.enums import (
    DataCategory,
    RiskLevel,
)


# ENISA Severity Methodology: Severity = DPC × EI × CB
# DPC — Data Processing Context (sensitivity of data categories)
# EI  — Ease of Identification (how easily subjects can be re-identified)
# CB  — Circumstances of Breach (malicious intent, encryption, number of subjects)

_HIGH_SENSITIVITY_CATEGORIES: frozenset[DataCategory] = frozenset({
    DataCategory.HEALTH,
    DataCategory.GENETIC,
    DataCategory.BIOMETRIC,
    DataCategory.RACIAL_ETHNIC,
    DataCategory.POLITICAL,
    DataCategory.RELIGIOUS,
    DataCategory.TRADE_UNION,
    DataCategory.SEXUAL,
    DataCategory.JUDICIAL,
    DataCategory.FINANCIAL,
    DataCategory.CREDENTIALS,
})

_VERY_HIGH_SENSITIVITY_CATEGORIES: frozenset[DataCategory] = frozenset({
    DataCategory.HEALTH,
    DataCategory.GENETIC,
    DataCategory.BIOMETRIC,
    DataCategory.CREDENTIALS,
})


def compute_risk_score(
    affected_data_categories: list[DataCategory],
    affected_persons_count_estimate: str,
    malicious_intent: bool,
    data_encrypted: bool,
    data_pseudonymised: bool,
    children_involved: bool,
    special_categories_art9: bool,
) -> RiskLevel:
    """Compute an indicative ENISA Severity score and map it to a RiskLevel.

    Applies a simplified DPC × EI × CB model from ENISA's Personal Data
    Breach Severity Methodology. The reporter may override the result by
    providing a `risk_justification`; this function supplies the side-panel
    suggestion, not a binding classification.

    DPC: 1=simple, 2=behavioural/contact, 3=financial/location, 4=special categories
    EI: 1=very hard to identify, 2=indirect, 3=direct
    CB: 0.5 (encrypted, not malicious) to 2.5 (malicious, many subjects, children)
    """
    # DPC
    data_cats = set(affected_data_categories)
    if data_cats & _VERY_HIGH_SENSITIVITY_CATEGORIES or special_categories_art9:
        dpc = 4.0
    elif data_cats & _HIGH_SENSITIVITY_CATEGORIES:
        dpc = 3.0
    elif DataCategory.CONTACT in data_cats or DataCategory.BEHAVIORAL in data_cats:
        dpc = 2.0
    else:
        dpc = 1.0

    # EI: presence of IDENTIFICATION or CREDENTIALS makes re-identification easy
    if DataCategory.IDENTIFICATION in data_cats or DataCategory.CREDENTIALS in data_cats:
        ei = 3.0
    elif DataCategory.CONTACT in data_cats:
        ei = 2.0
    else:
        ei = 1.0

    # CB: circumstances of breach
    cb = 1.0
    if malicious_intent:
        cb += 0.75
    if not data_encrypted and not data_pseudonymised:
        cb += 0.5
    if children_involved:
        cb += 0.5

    # Count factor
    try:
        count = int(affected_persons_count_estimate)
        if count > 10_000:
            cb += 0.75
        elif count > 1_000:
            cb += 0.5
        elif count > 100:
            cb += 0.25
    except ValueError:
        # "nieznana" — assume moderate
        cb += 0.5

    score = dpc * ei * cb

    if score > 4.0:
        return RiskLevel.VERY_HIGH
    if score > 3.0:
        return RiskLevel.HIGH
    if score >= 2.0:
        return RiskLevel.MEDIUM
    return RiskLevel.LOW
```

### `next_public_id` (kernel primitive)

The function `next_public_id(year: int, last_seq: int) -> PublicId` lives in `backend/src/naruszenia/kernel/shared_kernel/types.py` (or a dedicated `public_id.py` within `shared_kernel/`). The `slice-incident-intake` slice calls it via the `IncidentRepository.next_sequence(year)` driven port — the kernel function itself is pure and has no I/O.

Format: `AHE-{year}-{seq:03d}` e.g. `AHE-2026-001`.

### Domain events

```python
# backend/src/naruszenia/slices/incident_intake/domain/events.py

from dataclasses import dataclass

from naruszenia.kernel.shared_kernel.events import DomainEvent
from naruszenia.kernel.shared_kernel.types import IncidentId, PublicId, Timestamp


@dataclass(frozen=True)
class IncidentSubmitted(DomainEvent):
    """Published when a new breach report is successfully persisted.

    Subscribers: audit_log slice (writes INCIDENT_CREATED audit_event).
    Wiring lives in composition.py.
    """
    incident_id: IncidentId
    public_id: PublicId
    submitted_at: Timestamp
    reporter_anonymous: bool
```

### Domain exceptions

```python
# backend/src/naruszenia/slices/incident_intake/domain/exceptions.py

class IncidentValidationError(Exception):
    """Raised by the domain or use case when business invariants are violated.

    Translated to HTTP 422 by the driving adapter's exception handler.
    """

class DelayJustificationMissing(IncidentValidationError):
    """Report_date - incident_detected_date exceeds 72h but no reason was provided."""

class BreachCauseDetailMissing(IncidentValidationError):
    """breach_cause=OTHER but breach_cause_detail is absent or empty."""

class AnonymousReporterContactProvided(IncidentValidationError):
    """Reporter marked anonymous but provided identifying fields (email/name)."""

class SubjectsNotificationReasonMissing(IncidentValidationError):
    """subjects_notified=False but no justification was provided."""

class IdentifiedReporterFieldsMissing(IncidentValidationError):
    """reporter_anonymous=False but at least one of name/email/role is absent."""
```

---

## Application layer

### Driving port

```python
# backend/src/naruszenia/slices/incident_intake/application/ports/driving.py

from typing import Protocol

from naruszenia.slices.incident_intake.domain.entities import IncidentReport


class NewIncidentRequest(Protocol):
    """Value object passed from the HTTP adapter to the use case.

    Implemented by the Pydantic request schema in the driving adapter.
    Using Protocol here keeps the domain free of Pydantic.
    """
    ...  # fields match IncidentReport minus system-generated ones


from dataclasses import dataclass
from naruszenia.kernel.shared_kernel.types import PublicId
from naruszenia.slices.incident_intake.domain.enums import ReportStatus, RiskLevel


@dataclass(frozen=True)
class IncidentSubmitResult:
    """Return value of the SubmitIncident use case."""
    public_id: PublicId
    status: ReportStatus
    computed_risk_level: RiskLevel
```

The actual `SubmitIncident` callable type:

```python
from typing import Protocol

class SubmitIncident(Protocol):
    """Driving port — callable interface for submitting a breach report.

    Implemented by the use case factory ``make_submit_incident``.
    """
    def __call__(self, request: NewIncidentRequest) -> IncidentSubmitResult: ...
```

### Driven ports

```python
# backend/src/naruszenia/slices/incident_intake/application/ports/driven.py

from typing import Protocol

from naruszenia.kernel.shared_kernel.types import Timestamp
from naruszenia.slices.incident_intake.domain.entities import IncidentReport
from naruszenia.kernel.shared_kernel.events import DomainEvent


class IncidentRepository(Protocol):
    """Outbound port for persisting and sequencing incident reports.

    Each slice owns its own narrow Protocol — do NOT reuse from another slice.
    The concrete adapter is ``SqlAlchemyIncidentRepository``.
    """

    async def save(self, report: IncidentReport) -> IncidentReport:
        """Persist a new report; returns the saved entity unchanged."""
        ...

    async def next_sequence(self, year: int) -> int:
        """Return the next available sequence number for ``year``.

        Uses a SELECT MAX + FOR UPDATE advisory lock to prevent sequence gaps
        under concurrent requests.
        """
        ...


class EventPublisher(Protocol):
    """Narrow driven port for emitting domain events.

    Wired by composition.py to the kernel EventBus.
    """

    def publish(self, event: DomainEvent) -> None:
        """Dispatch ``event`` to all registered subscribers."""
        ...


class Clock(Protocol):
    """Driven port for the current time.

    Injected as a dependency so use-case unit tests can freeze time.
    """

    def now(self) -> Timestamp:
        """Return the current UTC timestamp."""
        ...
```

### Use case: `make_submit_incident`

```python
# backend/src/naruszenia/slices/incident_intake/application/use_cases/submit_incident.py

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from uuid import uuid4

from naruszenia.kernel.shared_kernel.types import IncidentId, PublicId, Timestamp
from naruszenia.slices.incident_intake.application.ports.driven import (
    Clock,
    EventPublisher,
    IncidentRepository,
)
from naruszenia.slices.incident_intake.application.ports.driving import (
    IncidentSubmitResult,
    NewIncidentRequest,
)
from naruszenia.slices.incident_intake.domain.entities import IncidentReport
from naruszenia.slices.incident_intake.domain.enums import ReportStatus
from naruszenia.slices.incident_intake.domain.events import IncidentSubmitted
from naruszenia.slices.incident_intake.domain.exceptions import (
    AnonymousReporterContactProvided,
    BreachCauseDetailMissing,
    DelayJustificationMissing,
    IdentifiedReporterFieldsMissing,
    SubjectsNotificationReasonMissing,
)
from naruszenia.slices.incident_intake.domain.risk_score import compute_risk_score


_72H = timedelta(hours=72)


@dataclass(frozen=True)
class _SubmitIncidentUseCase:
    """Orchestrates breach-report submission: validate → persist → publish.

    Composed from driven ports; no inheritance. Created once per request
    lifecycle by the factory function ``make_submit_incident``.
    """

    repo: IncidentRepository
    events: EventPublisher
    clock: Clock

    async def __call__(self, request: NewIncidentRequest) -> IncidentSubmitResult:
        """Execute the use case for one submission request."""
        now: Timestamp = self.clock.now()

        _validate_business_rules(request, now)

        year = now.year
        seq = await self.repo.next_sequence(year)
        public_id = PublicId(f"AHE-{year}-{seq:03d}")

        risk_level = compute_risk_score(
            affected_data_categories=request.affected_data_categories,
            affected_persons_count_estimate=request.affected_persons_count_estimate,
            malicious_intent=request.malicious_intent,
            data_encrypted=request.data_encrypted,
            data_pseudonymised=request.data_pseudonymised,
            children_involved=request.children_involved,
            special_categories_art9=request.special_categories_art9,
        )

        report = IncidentReport(
            report_id=IncidentId(uuid4()),
            public_id=public_id,
            report_date=now,
            report_type=request.report_type,
            status=ReportStatus.SUBMITTED,
            reporter_anonymous=request.reporter_anonymous,
            reporter_first_name=request.reporter_first_name,
            reporter_last_name=request.reporter_last_name,
            reporter_email=request.reporter_email,
            reporter_phone=request.reporter_phone,
            reporter_role=request.reporter_role,
            reporter_ip=request.reporter_ip,
            org_name=request.org_name,
            org_regon=request.org_regon,
            org_nip=request.org_nip,
            org_address=request.org_address,
            org_has_dpo=request.org_has_dpo,
            dpo_name=request.dpo_name,
            dpo_email=request.dpo_email,
            dpo_phone=request.dpo_phone,
            controller_contact_name=request.controller_contact_name,
            controller_contact_email=request.controller_contact_email,
            incident_occurred_date=request.incident_occurred_date,
            incident_occurred_time=request.incident_occurred_time,
            incident_detected_date=request.incident_detected_date,
            incident_detected_time=request.incident_detected_time,
            incident_location_system=request.incident_location_system,
            incident_summary=request.incident_summary,
            incident_description=request.incident_description,
            incident_detection_source=request.incident_detection_source,
            notification_delay_reason=request.notification_delay_reason,
            breach_type=request.breach_type,
            breach_cause=request.breach_cause,
            breach_cause_detail=request.breach_cause_detail,
            malicious_intent=request.malicious_intent,
            affected_person_categories=request.affected_person_categories,
            affected_data_categories=request.affected_data_categories,
            special_categories_art9=request.special_categories_art9,
            affected_persons_count_estimate=request.affected_persons_count_estimate,
            affected_records_count_estimate=request.affected_records_count_estimate,
            children_involved=request.children_involved,
            data_encrypted=request.data_encrypted,
            data_pseudonymised=request.data_pseudonymised,
            risk_level=risk_level,
            risk_justification=request.risk_justification,
            potential_consequences=request.potential_consequences,
            consequences_description=request.consequences_description,
            subjects_notified=request.subjects_notified,
            subjects_notification_reason=request.subjects_notification_reason,
            containment_measures=request.containment_measures,
            remediation_measures=request.remediation_measures,
            communication_with_subjects=request.communication_with_subjects,
            supervisory_authority_notified=request.supervisory_authority_notified,
            supervisory_notification_date=request.supervisory_notification_date,
            consent_data_processing=request.consent_data_processing,
            declaration_truthfulness=request.declaration_truthfulness,
            declaration_date=now,
        )

        saved = await self.repo.save(report)

        self.events.publish(IncidentSubmitted(
            incident_id=saved.report_id,
            public_id=saved.public_id,
            submitted_at=saved.report_date,
            reporter_anonymous=saved.reporter_anonymous,
        ))

        return IncidentSubmitResult(
            public_id=saved.public_id,
            status=saved.status,
            computed_risk_level=risk_level,
        )


def _validate_business_rules(request: NewIncidentRequest, now: Timestamp) -> None:
    """Enforce cross-field business invariants not expressible in Pydantic alone.

    Raises a domain exception (subclass of IncidentValidationError) on violation.
    Pydantic handles syntactic validation; this function handles semantic rules.
    """
    from datetime import datetime, timezone

    # Anonymous/identified mode integrity
    if request.reporter_anonymous:
        if any([request.reporter_first_name, request.reporter_last_name, request.reporter_email]):
            raise AnonymousReporterContactProvided(
                "Anonymous submission must not include reporter name or email."
            )
    else:
        missing = [
            f for f in ("reporter_first_name", "reporter_last_name", "reporter_email", "reporter_role")
            if not getattr(request, f, None)
        ]
        if missing:
            raise IdentifiedReporterFieldsMissing(
                f"Identified submission missing required fields: {missing}"
            )

    # 72-hour delay rule (Art. 33 ust. 1 RODO)
    detected_dt = datetime.combine(
        request.incident_detected_date, datetime.min.time(), tzinfo=timezone.utc
    )
    if (now - detected_dt) > _72H and not request.notification_delay_reason:
        raise DelayJustificationMissing(
            "Submission is more than 72h after detection; notification_delay_reason is required."
        )

    # breach_cause = OTHER requires detail
    from naruszenia.slices.incident_intake.domain.enums import BreachCause
    if request.breach_cause is BreachCause.OTHER and not request.breach_cause_detail:
        raise BreachCauseDetailMissing(
            "breach_cause=OTHER requires breach_cause_detail."
        )

    # subjects_notified = False requires reason
    if not request.subjects_notified and not request.subjects_notification_reason:
        raise SubjectsNotificationReasonMissing(
            "subjects_notified=False requires subjects_notification_reason."
        )


def make_submit_incident(
    repo: IncidentRepository,
    events: EventPublisher,
    clock: Clock,
) -> _SubmitIncidentUseCase:
    """Factory function — the public entry point for the composition root.

    Returns a composed, callable use-case object. The composition root
    calls this once at startup and passes the result into the HTTP adapter.
    """
    return _SubmitIncidentUseCase(repo=repo, events=events, clock=clock)
```

---

## Adapters

### Driving: HTTP router

```python
# backend/src/naruszenia/slices/incident_intake/adapters/driving/http_incidents.py
```

**Pydantic request schema** (`IncidentCreateRequest(BaseModel)`) mirrors the `IncidentReport` entity fields but:
- Omits system-generated fields: `report_id`, `public_id`, `report_date`, `status`, `declaration_date`.
- Adds `reporter_ip` extracted server-side from `request.client.host`.
- Uses Pydantic `Field` validators for length constraints and regex (matches schema-formularza.md §1).
- `affected_persons_count_estimate` and `affected_records_count_estimate` validated against `^\d+$|^nieznana$`.

**Pydantic response schema** (`SubmitIncidentResponse(BaseModel)`):
```python
class SubmitIncidentResponse(BaseModel):
    public_id: str        # e.g. "AHE-2026-001"
    status: str           # "SUBMITTED"
    computed_risk_level: str   # "LOW" | "MEDIUM" | "HIGH" | "VERY_HIGH"
```

**Rate limiting**: `slowapi.Limiter` with key function `get_remote_address`. The limit `"10/minute"` is passed via the `IntakeConfig` value object from the composition root — the adapter never reads env directly. Decorated with `@limiter.limit(config.rate_limit_string)`.

**HTTP semantics**:
- `POST /api/incidents` → 201 Created with `SubmitIncidentResponse` body.
- `POST /api/incidents` validation failure → 422 Unprocessable Entity with field-level error detail (FastAPI default for Pydantic + custom handler for `IncidentValidationError`).
- Rate limit exceeded → 429 Too Many Requests with `Retry-After: 60` header.

**CORS**: configured at the FastAPI app level in `composition.py`; not the router's responsibility.

### Driven: SQLAlchemy repository

```python
# backend/src/naruszenia/slices/incident_intake/adapters/driven/sqlalchemy_incident_repository.py
```

**DDL skeleton** (source of truth for the Alembic migration):

```sql
CREATE TABLE incident (
    -- Section A
    report_id           UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    public_id           TEXT        NOT NULL UNIQUE,           -- AHE-2026-001
    report_date         TIMESTAMPTZ NOT NULL,
    report_type         TEXT        NOT NULL,                  -- ReportType enum
    status              TEXT        NOT NULL DEFAULT 'SUBMITTED',

    -- Section B
    reporter_anonymous  BOOLEAN     NOT NULL,
    reporter_first_name TEXT,
    reporter_last_name  TEXT,
    reporter_email      TEXT,
    reporter_phone      TEXT,
    reporter_role       TEXT,
    reporter_ip         INET,                                  -- nulled after 72h (PRD-016)

    -- Section C
    org_name                    TEXT        NOT NULL,
    org_regon                   TEXT,
    org_nip                     TEXT,
    org_address                 TEXT,
    org_has_dpo                 BOOLEAN     NOT NULL,
    dpo_name                    TEXT,
    dpo_email                   TEXT,
    dpo_phone                   TEXT,
    controller_contact_name     TEXT,
    controller_contact_email    TEXT,

    -- Section D
    incident_occurred_date      DATE        NOT NULL,
    incident_occurred_time      TEXT,
    incident_detected_date      DATE        NOT NULL,
    incident_detected_time      TEXT,
    incident_location_system    TEXT        NOT NULL,
    incident_summary            TEXT        NOT NULL,
    incident_description        TEXT        NOT NULL,
    incident_detection_source   TEXT        NOT NULL,
    notification_delay_reason   TEXT,

    -- Section E
    breach_type         TEXT[]      NOT NULL,                  -- PostgreSQL ARRAY
    breach_cause        TEXT        NOT NULL,
    breach_cause_detail TEXT,
    malicious_intent    BOOLEAN     NOT NULL,

    -- Section F
    affected_person_categories      TEXT[]      NOT NULL,
    affected_data_categories        TEXT[]      NOT NULL,
    special_categories_art9         BOOLEAN     NOT NULL,
    affected_persons_count_estimate TEXT        NOT NULL,
    affected_records_count_estimate TEXT        NOT NULL,
    children_involved               BOOLEAN     NOT NULL,
    data_encrypted                  BOOLEAN     NOT NULL,
    data_pseudonymised              BOOLEAN     NOT NULL,

    -- Section G
    risk_level                  TEXT        NOT NULL,
    risk_justification          TEXT        NOT NULL,
    potential_consequences      TEXT[]      NOT NULL,
    consequences_description    TEXT        NOT NULL,
    subjects_notified           BOOLEAN     NOT NULL,
    subjects_notification_reason TEXT,

    -- Section H
    containment_measures            TEXT        NOT NULL,
    remediation_measures            TEXT,
    communication_with_subjects     TEXT,
    supervisory_authority_notified  BOOLEAN     NOT NULL,
    supervisory_notification_date   DATE,

    -- Section J
    consent_data_processing     BOOLEAN     NOT NULL,
    declaration_truthfulness    BOOLEAN     NOT NULL,
    declaration_date            TIMESTAMPTZ NOT NULL
);

-- Indexes for the admin review slice's list queries (anticipatory)
CREATE INDEX idx_incident_status      ON incident(status);
CREATE INDEX idx_incident_report_date ON incident(report_date DESC);
CREATE INDEX idx_incident_public_id   ON incident(public_id);

-- Partial index for IP anonymisation job
CREATE INDEX idx_incident_reporter_ip_notnull
    ON incident(report_date)
    WHERE reporter_ip IS NOT NULL;
```

### Alembic migration

File: `backend/alembic/versions/<timestamp>_create_incident_table.py`

Structure:
- `upgrade()`: `op.execute(CREATE TABLE incident ...)` + index creation statements above.
- `downgrade()`: `op.drop_table("incident")`.
- The migration must be generated with `alembic revision --autogenerate -m "create incident table"` after the SQLAlchemy model is implemented, then hand-reviewed for correctness of ARRAY types and INET.

---

## OWASP Top 10 coverage table

| OWASP 2021 | Risk | Mitigation in this slice | Location |
|---|---|---|---|
| A01 Broken Access Control | Public endpoint must not expose internal IDs | `report_id` (UUID) never returned in response; only `public_id` (AHE-format) is returned | `http_incidents.py` → `SubmitIncidentResponse` |
| A02 Cryptographic Failures | Reporter IP must not persist longer than needed | `reporter_ip` stored as `INET`; PRD-016 scheduled job nulls it after 72h | `sqlalchemy_incident_repository.py`, `entities.py` |
| A03 Injection (SQL) | User-controlled strings reach the database | SQLAlchemy ORM parameterised queries; no raw SQL string formatting | `sqlalchemy_incident_repository.py` |
| A03 Injection (XSS) | Free-text fields stored and later rendered | Fields stored as plain text; encoding responsibility delegated to frontend renderer. Backend sets `Content-Security-Policy` header via middleware in `composition.py` | `composition.py` (CSP middleware) |
| A04 Insecure Design | Unbounded file-like text could cause DoS | All `str` fields have `max_length` enforced by Pydantic `Field(max_length=...)` matching schema-formularza.md §1 | `http_incidents.py` request schema |
| A05 Security Misconfiguration | Mass assignment of system-generated fields | `report_id`, `report_date`, `status`, `public_id`, `declaration_date` are NOT present in `IncidentCreateRequest`; they are set exclusively by the use case | `submit_incident.py`, `http_incidents.py` |
| A07 ID and Access Management (IDOR) | Public ID must not reveal internal auto-increment | `public_id` uses a zero-padded sequential counter scoped to year; does not expose row `report_id` UUID; IDOR risk minimal because no lookup endpoint in this slice | `entities.py`, kernel `next_public_id` |
| A09 Security Logging and Monitoring | All submissions must be audit-logged | `IncidentSubmitted` event published on every successful save; audit_log slice subscribes and writes an immutable `INCIDENT_CREATED` record | `submit_incident.py` → `events.py` |
| A06 Vulnerable Components | Rate limiting prevents brute-force and DoS | `slowapi` `@limiter.limit("10/minute")` on `POST /api/incidents` (PRD-017); 429 + `Retry-After` on excess | `http_incidents.py` |
| A08 Software and Data Integrity | Enum values prevent arbitrary string injection | All enum fields validated against `StrEnum` members by Pydantic; unknown values → 422 before reaching the domain | `enums.py`, `http_incidents.py` |

---

## Decision log

**Q1: Why store `reporter_ip` as PostgreSQL `INET` rather than `TEXT`?**

`INET` enforces that the stored value is a valid IPv4 or IPv6 address at the database level — a secondary guard after Pydantic validation. It also enables efficient range queries (e.g. `WHERE reporter_ip <<= '10.0.0.0/8'`) if abuse detection is added later. The scheduler job that nulls the column after 72h (PRD-016) is simpler with a typed column because it can use `IS NOT NULL` directly. GDPR Art. 5(1)(e) storage-limitation principle is the legal basis for the timed nulling.

**Q2: How does this slice handle staged submission (wstępne / kompletne / uzupełniające) without involving the auth slice?**

Each submitted report is a self-contained row. The `report_type` field (`PRELIMINARY` / `COMPLETE` / `SUPPLEMENTARY`) is set by the reporter at submission time. A `PRELIMINARY` submission relaxes the completeness requirement on optional text fields (no domain rule mandates that all optional narrative fields are filled for PRELIMINARY mode). A `SUPPLEMENTARY` submission references the original `public_id` in the request and creates a new linked row — the admin review slice is responsible for linking them. This slice is stateless per-request: it creates a row, it does not update existing rows. Updating requires admin auth and belongs in `slice-admin-review`. This separation keeps the public endpoint unauthenticated and append-only, which is the correct GDPR posture (reporters can always add information; they cannot retract or modify).

**Q3: Where does ENISA scoring live — domain or adapter?**

In the domain (`domain/risk_score.py`) as a pure function with no I/O. This means it can be unit-tested without any HTTP or database setup, and its result is deterministic for a given input tuple. The use case calls it, sets `risk_level` on the entity, and persists the computed value. The reporter sees the suggestion; they are expected to supply a `risk_justification` that can override the mechanical score in the DPO's reading — this is consistent with EDPB Guidelines 9/2022 which make the administrator responsible for the risk assessment, not an algorithm. The side-panel in the frontend calls `compute_risk_score`-equivalent logic on the client for immediate feedback, but the authoritative value is always computed server-side on submit and stored.

**Q4: Why use `TEXT` (not `INTEGER`) for `affected_persons_count_estimate` and `affected_records_count_estimate`?**

The schema (schema-formularza.md §1 section F) explicitly allows the value `"nieznana"` (unknown). This is legally meaningful: Art. 33(3)(a) requires "przybliżona liczba" (approximate number) — but if the breach has not yet been fully scoped, the administrator may not know. Forcing an integer column would require a sentinel value like `-1` or a separate boolean column, both of which are semantically awkward and error-prone for admin exports. TEXT with a regex validator (`^\d+$|^nieznana$`) is cleaner and maps directly to the UODO form's behaviour. The column is indexed only when needed (the admin review slice will add GIN indexes if full-text search is required).

**Q5: Why does the `IncidentRepository` driven port include `next_sequence` rather than delegating sequence generation entirely to the kernel?**

The sequence must be scoped to year (AHE-2026-001, AHE-2026-002, … AHE-2027-001, …) and must be gap-free to satisfy the internal register's auditability requirement. A PostgreSQL `SEQUENCE` object is year-unaware. The repository adapter uses `SELECT COALESCE(MAX(seq_num), 0) + 1 FROM incident WHERE year = $1 FOR UPDATE` within the same transaction as the INSERT — this gives a serialisable increment without a separate sequence object. Placing the method on the `IncidentRepository` port means the driven port is the only thing the use case knows about; the kernel only provides `next_public_id(year, seq)` as a pure formatter, not a sequence generator. This is cleaner than a separate `SequencePort` Protocol for a single use case.
