# Design: slice-admin-review

## Domain

All types live under `backend/src/naruszenia/slices/admin_review/domain/`.
They are pure Python — no FastAPI, no SQLAlchemy, no I/O. All dataclasses are `frozen=True`.

---

### `value_objects.py`

```python
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum


class IncidentStatus(StrEnum):
    """Closed set of lifecycle states for an incident.

    Maps 1:1 to the ``status`` column on the ``incident`` table.
    Transitions are validated in the UpdateIncident use case.
    """

    SUBMITTED = "SUBMITTED"
    IN_REVIEW = "IN_REVIEW"
    PENDING_INFO = "PENDING_INFO"
    ESCALATED_UODO = "ESCALATED_UODO"
    CLOSED_NO_BREACH = "CLOSED_NO_BREACH"
    CLOSED_RESOLVED = "CLOSED_RESOLVED"
    ARCHIVED = "ARCHIVED"


class RiskLevel(StrEnum):
    """ENISA risk classification stored per incident.

    Matches the ``risk_level`` column populated by incident-intake
    and optionally overridden by the admin via PATCH.
    """

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    VERY_HIGH = "VERY_HIGH"


@dataclass(frozen=True)
class AdminId:
    """Identifies the authenticated admin performing an action.

    Wraps the UUID extracted from the access JWT ``sub`` claim.
    Passed by the driving adapter into every use case that mutates data.
    """

    value: uuid.UUID

    def __str__(self) -> str:
        """Return the UUID as a canonical string."""
        return str(self.value)


@dataclass(frozen=True)
class Pagination:
    """Offset-based pagination parameters.

    ``limit`` is capped at 100 by the HTTP adapter before construction.
    ``offset`` must be non-negative.
    """

    limit: int
    offset: int

    def __post_init__(self) -> None:
        """Validate bounds after frozen construction."""
        if self.limit < 1 or self.limit > 100:
            raise ValueError(f"limit must be 1..100, got {self.limit}")
        if self.offset < 0:
            raise ValueError(f"offset must be >= 0, got {self.offset}")


@dataclass(frozen=True)
class ListFilter:
    """Declarative filter applied to the incident list query.

    All fields are optional — a filter with all fields None returns all incidents.
    ``reporter_email`` is a case-insensitive partial match (SQL ILIKE %value%).
    ``date_from`` / ``date_to`` are inclusive bounds on ``incident.report_date``.
    ``sort_by`` accepts "report_date" (default) or "status".
    ``sort_dir`` accepts "asc" or "desc" (default "desc").
    """

    status: IncidentStatus | None = None
    risk_level: RiskLevel | None = None
    date_from: date | None = None
    date_to: date | None = None
    reporter_email: str | None = None
    sort_by: str = "report_date"
    sort_dir: str = "desc"
```

---

### `entities.py`

```python
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime

from naruszenia.slices.admin_review.domain.value_objects import (
    IncidentStatus,
    RiskLevel,
)


@dataclass(frozen=True)
class AuditEventSummary:
    """Read projection of one audit_event row for the timeline view.

    ``actor_ip`` may be None when the event was created by a system job
    (e.g. IP anonymisation), or anonymised to a subnet string after 72h.
    ``payload`` is the JSON payload stored verbatim at write time.
    """

    event_id: uuid.UUID
    event_type: str
    actor_id: uuid.UUID | None
    actor_ip: str | None
    incident_id: uuid.UUID | None
    created_at: datetime
    payload: dict[str, object]


@dataclass(frozen=True)
class IncidentSummary:
    """Lightweight list-view projection of an incident.

    Contains only the fields required for the admin list page.
    Does not include all form sections — use ``IncidentDetail`` for that.
    ``reporter_email`` is None when the incident is anonymous.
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

    Includes all form sections A–J plus derived arrays for notes and
    the audit timeline. The ``notes`` field is a filtered view of
    audit events with ``event_type=NOTE_ADDED`` presented as plain text.
    The ``audit_timeline`` field is all audit events sorted oldest-first.
    """

    # Section A
    report_id: uuid.UUID
    public_id: str
    report_date: datetime
    report_type: str
    status: IncidentStatus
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
    """A tagged-union wrapper for the two mutation variants carried in PATCH.

    Only one of ``text`` or ``status`` will be set per request.
    ``risk_level`` and ``supervisory_*`` fields may appear alongside status.
    The use case validates the invariant: at least one field must differ
    from the current stored value.
    """

    text: str | None
    status: IncidentStatus | None
    risk_level: RiskLevel | None
    supervisory_authority_notified: bool | None
    supervisory_notification_date: date | None
```

---

### `events.py`

```python
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class IncidentStatusChanged:
    """Domain event emitted when an admin changes incident status.

    Cross-slice events are published to the kernel EventBus; single-slice
    events remain local. This is local — no other slice currently subscribes.
    """

    incident_id: uuid.UUID
    public_id: str
    old_status: str
    new_status: str
    changed_by: uuid.UUID
    changed_at: datetime


@dataclass(frozen=True)
class IncidentNoteAdded:
    """Domain event emitted when an internal note is appended.

    Internal to admin_review slice. Not published cross-slice.
    """

    incident_id: uuid.UUID
    public_id: str
    note_text: str
    added_by: uuid.UUID
    added_at: datetime
```

---

### `exceptions.py`

```python
from __future__ import annotations


class IncidentNotFound(Exception):
    """Raised when an incident with the given public_id does not exist."""


class InvalidStatusTransition(Exception):
    """Raised when the requested status is not a valid transition from current."""


class NoteTextTooLong(Exception):
    """Raised when internal note text exceeds 2000 characters."""


class SupervisoryDateRequired(Exception):
    """Raised when supervisory_authority_notified=TRUE but date is absent (PRD-033)."""


class SupervisoryDateInFuture(Exception):
    """Raised when supervisory_notification_date is later than today (PRD-033)."""
```

---

## Ports

### `application/ports/driving.py`

```python
from __future__ import annotations

from typing import Protocol

from naruszenia.slices.admin_review.domain.entities import (
    IncidentDetail,
    IncidentSummary,
)
from naruszenia.slices.admin_review.domain.value_objects import (
    AdminId,
    AdminNote,
    ListFilter,
    Pagination,
)


class ListIncidents(Protocol):
    """Inbound port: returns a filtered, paginated list of incident summaries."""

    async def __call__(
        self,
        filter: ListFilter,
        pagination: Pagination,
    ) -> tuple[list[IncidentSummary], int]:
        """Return (items, total_count) for the given filter and pagination."""
        ...


class ShowIncident(Protocol):
    """Inbound port: returns the full detail of a single incident."""

    async def __call__(self, public_id: str) -> IncidentDetail:
        """Fetch a complete incident or raise IncidentNotFound."""
        ...


class UpdateIncident(Protocol):
    """Inbound port: applies a PATCH mutation to an incident."""

    async def __call__(
        self,
        public_id: str,
        note: AdminNote,
        actor: AdminId,
        actor_ip: str | None,
    ) -> IncidentDetail:
        """Mutate the incident and return the updated detail view."""
        ...


class ShowAuditTimeline(Protocol):
    """Inbound port: returns the ordered audit timeline for one incident."""

    async def __call__(self, public_id: str) -> list[AuditEventSummary]:
        """Fetch all audit events for the incident, sorted oldest-first."""
        ...
```

### `application/ports/driven.py`

```python
from __future__ import annotations

import uuid
from datetime import date
from typing import Protocol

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


class IncidentReader(Protocol):
    """Outbound port: read-only access to the incident table.

    Owned by admin_review. Does NOT import from incident_intake — the
    composition root wires both slices to the same underlying SQLAlchemy
    table. This port declares only the shape this slice needs.
    """

    async def list(
        self,
        filter: ListFilter,
        pagination: Pagination,
    ) -> tuple[list[IncidentSummary], int]:
        """Return (summaries, total_count) matching the filter."""
        ...

    async def get_by_public_id(self, public_id: str) -> IncidentDetail | None:
        """Return full detail or None if not found."""
        ...


class IncidentMutator(Protocol):
    """Outbound port: write access to incident fields.

    Each method executes inside a single database transaction.
    The caller is responsible for appending an audit event in the
    same transaction via AuditLog.
    """

    async def update_status(
        self,
        report_id: uuid.UUID,
        new_status: IncidentStatus,
    ) -> None:
        """Persist a status change."""
        ...

    async def update_risk_level(
        self,
        report_id: uuid.UUID,
        risk_level: RiskLevel,
    ) -> None:
        """Persist an admin risk_level override."""
        ...

    async def update_supervisory_fields(
        self,
        report_id: uuid.UUID,
        supervisory_authority_notified: bool,
        supervisory_notification_date: date | None,
    ) -> None:
        """Persist supervisory notification fields."""
        ...


class AuditEventReader(Protocol):
    """Outbound port: read-only access to the audit_event table.

    Owned by admin_review. Fetches the timeline for one incident.
    Not to be confused with the AuditLog write port (kernel alias).
    """

    async def list_for_incident(
        self,
        incident_id: uuid.UUID,
    ) -> list[AuditEventSummary]:
        """Return all audit events for the incident, sorted ascending by created_at."""
        ...


class AdminAuthDependency(Protocol):
    """Outbound port: verifies the admin access JWT.

    Wraps the kernel ``decode_access`` function. Returns an AdminId on
    success; raises an appropriate HTTP exception (401/403) on failure.
    The slice never issues tokens — it only consumes the result.
    """

    async def __call__(self) -> AdminId:
        """Verify the bearer token in the current request and return AdminId."""
        ...
```

---

## Use Cases

Each use case is a factory function returning a callable — consistent with the conventions.md "imperative verb phrase + make_ prefix" naming convention.

### `make_list_incidents`

```python
def make_list_incidents(
    reader: IncidentReader,
) -> ListIncidents:
    """Factory: bind a reader and return the ListIncidents callable.

    No mutation; no audit write. Read-only admin operation.
    The driving adapter writes a LIST_VIEW audit event if configured —
    that is optional and controlled by composition.py, not mandated here.
    """
    async def list_incidents(
        filter: ListFilter,
        pagination: Pagination,
    ) -> tuple[list[IncidentSummary], int]:
        return await reader.list(filter, pagination)

    return list_incidents
```

### `make_show_incident`

```python
def make_show_incident(
    reader: IncidentReader,
    audit_reader: AuditEventReader,
) -> ShowIncident:
    """Factory: bind reader + audit_reader, return ShowIncident callable.

    Fetches full detail and merges the audit timeline. Raises
    IncidentNotFound when public_id does not match any row.
    """
```

### `make_update_incident`

```python
def make_update_incident(
    reader: IncidentReader,
    mutator: IncidentMutator,
    audit_log: AuditLog,
) -> UpdateIncident:
    """Factory: bind reader + mutator + audit_log, return UpdateIncident callable.

    Validates the AdminNote payload (status transition, note length, PRD-033
    supervisory date invariant). Calls the appropriate mutator method.
    Appends exactly one audit_event in the same transaction. Returns the
    refreshed IncidentDetail via reader.get_by_public_id post-mutation.
    """
```

### `make_show_audit`

```python
def make_show_audit(
    reader: IncidentReader,
    audit_reader: AuditEventReader,
) -> ShowAuditTimeline:
    """Factory: bind reader + audit_reader, return ShowAuditTimeline callable.

    Verifies the incident exists (raises IncidentNotFound if not), then
    delegates to audit_reader.list_for_incident. Returned list is sorted
    oldest-first (audit_reader contract guarantees this).
    """
```

---

## Adapters

### Driving HTTP — `adapters/driving/http_admin_review.py`

Single `APIRouter` with four routes. All routes declare `Depends(require_admin)` as a FastAPI dependency — this calls `AdminAuthDependency.__call__()` which internally uses the kernel `decode_access` function. The admin's UUID and request IP are forwarded to PATCH use cases.

Pydantic schemas (defined inline in the adapter, not in domain):

```python
class IncidentListResponse(BaseModel):
    """Paginated envelope for GET /api/incidents."""
    model_config = ConfigDict(extra="forbid")
    items: list[IncidentSummarySchema]
    total: int
    returned: int
    offset: int

class PatchIncidentRequest(BaseModel):
    """Request body for PATCH /api/incidents/{public_id}."""
    model_config = ConfigDict(extra="forbid")
    status: IncidentStatus | None = None
    internal_note: str | None = Field(None, max_length=2000)
    risk_level: RiskLevel | None = None
    supervisory_authority_notified: bool | None = None
    supervisory_notification_date: date | None = None
```

HTTP error mapping:
- `IncidentNotFound` → HTTP 404
- `InvalidStatusTransition` → HTTP 422 with field-level detail
- `SupervisoryDateRequired` → HTTP 422 with `supervisory_notification_date` as failing field
- `SupervisoryDateInFuture` → HTTP 422
- `NoteTextTooLong` → HTTP 422
- JWT invalid/missing → HTTP 401 (raised by `require_admin`)

### Driven SQLAlchemy — each is its OWN class, no shared base

`SqlalchemyIncidentReader` — queries the existing `incident_table` from incident-intake's `models.py` (accessed via `naruszenia.kernel.persistence.base_metadata.metadata`, not by importing from the other slice). Implements `IncidentReader`.

`SqlalchemyIncidentMutator` — issues `UPDATE` statements against `incident_table` within the session's transaction scope. Implements `IncidentMutator`.

`SqlalchemyAuditEventReader` — queries `audit_event` table (kernel). Implements `AuditEventReader`.

All three classes are `@dataclass(frozen=True)` holding a `session: AsyncSession`. No inheritance. No shared helper base class.

---

## DDL Changes

No new tables. The slice reads and writes to existing tables:
- `incident` (defined by incident-intake, accessed via shared metadata)
- `audit_event` (defined by kernel)

### Proposed Alembic migration: composite index for list filter performance

```python
# alembic revision: add_admin_review_composite_index
# Justification: GET /api/incidents?status=IN_REVIEW&date_from=... is the
# primary list query. A composite index on (status, report_date) enables
# index-only scans for the most common filter combination.

op.create_index(
    "idx_incident_status_report_date",
    "incident",
    ["status", "report_date"],
)
```

This index supplements the existing `idx_incident_status` and `idx_incident_report_date` single-column indexes already defined in incident-intake's `models.py`.

---

## OWASP Coverage Table

| OWASP Top 10 (2021) | Risk | Admin-review mitigation |
|---|---|---|
| A01 — Broken Access Control | Admin list/detail/PATCH endpoint exposed to unauthenticated callers | Every route requires `Depends(require_admin)`; 401 on missing/invalid JWT; no reporter-facing route in this slice. |
| A01 — IDOR | Internal `report_id` UUID leaked via URL | All routes use `public_id` (format `AHE-YYYY-NNN`) as the URL path parameter; internal UUID never appears in any response or URL. |
| A02 — Cryptographic Failures | Access token intercepted | Token is short-lived (15 min TTL); verified by kernel `decode_access` (HS256); slice never stores or logs raw tokens. |
| A03 — Injection | SQL injection via filter/search params | All queries use SQLAlchemy bound parameters; no string interpolation in SQL; `reporter_email` partial match uses `column.ilike(:param)`. |
| A04 — Insecure Design | Mass assignment via PATCH body | `PatchIncidentRequest` uses `extra="forbid"` on Pydantic model; unknown fields return 422 immediately. |
| A05 — Security Misconfiguration | CORS misconfiguration exposes admin API | CORS configured at the FastAPI app level (composition.py + kernel Settings) — not per-slice; admin routes are not CORS-permissive. |
| A07 — Broken Auth (rate limit) | Brute-force token forgery | Access token rate-limit is enforced by kernel RateLimiter on the `auth` slice login endpoint; admin-review itself does not need a separate limiter (tokens already expire in 15 min). |
| A09 — Logging Failures | Mutations not recorded | Every PATCH writes exactly one `audit_event` in the same database transaction via `AuditLog.append`; transaction rollback also rolls back the audit write, preventing silent mutations. |

---

## Decision Log

### Q1: Why a separate `IncidentReader` Protocol instead of reusing incident-intake's repository?

Slices may NOT import from each other (architecture rule enforced by import-linter). Even if both protocols are backed by the same SQLAlchemy table, each slice declares the narrowest possible interface it needs. `IncidentReader` exposes `list` and `get_by_public_id` — the two read operations admin-review requires. Incident-intake's repository exposes `save`, `next_sequence`, etc., which admin-review has no business calling. Interface Segregation Principle: callers should not depend on methods they do not use.

### Q2: How does the slice get the admin user ID from the JWT?

The kernel exposes a free function `decode_access(token: str) -> AccessClaims`. The `AdminAuthDependency` adapter (wired in `composition.py`) wraps this into a FastAPI `Depends` callable that extracts the Bearer token from the `Authorization` header, calls `decode_access`, extracts `claims.sub` (a UUID string), and returns `AdminId(uuid.UUID(claims.sub))`. The slice's use cases receive `AdminId` as a plain value — they are unaware of JWTs, FastAPI, or HTTP.

### Q3: Why does PATCH not require an If-Match etag for optimistic concurrency?

An etag/If-Match guard is the correct solution for concurrent edits in high-throughput systems. In the project's single-DPO context (benchmarks.md: "profil docelowy: mała/średnia organizacja"), concurrent admin sessions are not a design requirement. Adding etag handling would complicate the client significantly (frontend must store etag on every GET, pass it on every PATCH, handle 412). The simpler approach — last-write-wins within a single database transaction — is adequate for v1. A future change can layer etag support on top without modifying the Protocol surface.

### Q4: How are concurrent PATCHes ordered?

SQLAlchemy `UPDATE ... WHERE report_id = :id` acquires a row-level lock in PostgreSQL (via `SELECT FOR UPDATE` if needed). The current design uses `UPDATE` directly without explicit `SELECT FOR UPDATE`, relying on PostgreSQL's row-level locking semantics for single-row updates. Two simultaneous PATCHes will serialize at the database level: the second will see the result of the first. Each writes its own `audit_event` row, so the timeline will show both mutations in order. This is acceptable for v1 (single-DPO model).

### Q5: Why is pagination cursor-less (offset-based)?

Cursor-based pagination is superior for large, fast-changing datasets because it avoids the "page drift" problem. However, the admin list dataset is bounded by the 12-month retention policy (PRD-025) and unlikely to exceed a few thousand rows in a single organisation's instance. Offset pagination is simpler to implement, simpler to reason about in the UI (TanStack Query page parameter), and sufficient for the expected data volume. Cursor-based pagination can be introduced in a later change without breaking the current Protocol surface (`ListFilter` would gain an optional `cursor` field).
