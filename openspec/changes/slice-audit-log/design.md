# Design: slice-audit-log

## Hexagonal layer overview

```
adapters/driving/http_audit_log.py      ← FastAPI router (GET endpoints, JWT-protected)
        │  calls driving Protocols
        ▼
application/ports/driving.py            ← ListAuditEvents / ExportAuditEvents /
                                           AnonymiseOldIps / EnforceRetention Protocols
application/use_cases/*.py              ← make_list_audit_events / make_export_audit_events /
                                           make_anonymise_old_ips / make_enforce_retention
        │  calls driven Protocols
        ▼
application/ports/driven.py             ← AuditEventReader / IpAnonymiser /
                                           RetentionEnforcer / DeletionLogWriter / Clock
        │  implemented by
        ▼
adapters/driven/sqlalchemy_*.py         ← concrete SQLAlchemy 2 (async) adapters
        │  queries from
        ▼
domain/                                 ← pure projections, value objects, policies
```

Kernel imports allowed from this slice:

- `naruszenia.kernel.observability.audit_event` — `AuditLog` Protocol, `AuditEntry`, `AuditEventType` (jobs write their own completion events via the kernel port)
- `naruszenia.kernel.shared_kernel.types` — `UserId`, `IncidentId`, `Timestamp`
- `naruszenia.kernel.persistence.base_metadata` — `metadata` (for table access; `audit_event` and `incident` tables are already registered)
- `naruszenia.kernel.security.tokens` — `decode_access` (for the JWT dependency in the HTTP adapter)

No imports from other slices. The slice queries `audit_event` and `incident` tables directly via SQLAlchemy — it does NOT import from `slices.incident_intake` or any other slice module.

---

## Domain

### `AuditEventView` — `domain/projections.py`

```python
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class AuditEventView:
    """Read projection of a single audit_event row.

    Immutable value object returned by AuditEventReader. Contains only the
    fields needed for the list/export surface — no mutable state, no ORM
    coupling. The id is the audit_event UUID; incident_id and actor_id may
    be NULL when the event is cross-incident or system-generated.
    """

    id: UUID
    event_type: str
    actor_id: UUID | None
    actor_ip: str | None
    incident_id: UUID | None
    payload: dict | None
    occurred_at: datetime
```

### `AuditFilter` — `domain/value_objects.py`

```python
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class AuditFilter:
    """Query parameters for filtering the audit event list.

    All fields are optional (None = no filter applied). date_from and
    date_to are inclusive bounds on occurred_at. When both limit and offset
    are None the caller receives an unbounded result set — used by the CSV
    export path only.
    """

    event_type: str | None = None
    incident_id: UUID | None = None
    actor_id: UUID | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    limit: int | None = 50
    offset: int | None = 0
```

### `RetentionPolicy` — `domain/value_objects.py`

```python
@dataclass(frozen=True)
class RetentionPolicy:
    """Configuration value object for the data retention job.

    max_age_days is the ceiling: rows older than this (based on occurred_at
    for audit_event and created_at for incident) are candidates for deletion.
    The default of 365 days satisfies PRD-025 (12-month retention).
    """

    max_age_days: int = 365
```

### `AnonymisationPolicy` — `domain/value_objects.py`

```python
@dataclass(frozen=True)
class AnonymisationPolicy:
    """Configuration value object for the IP anonymisation job.

    grace_period_hours is the minimum age (based on occurred_at /
    created_at) before a non-null IP address is anonymised. The default
    of 72 hours satisfies PRD-016 (RODO Art. 5 data minimisation).
    """

    grace_period_hours: int = 72
```

### `DeletionLogEntry` — `domain/value_objects.py`

```python
@dataclass(frozen=True)
class DeletionLogEntry:
    """Value object written to archival_deletion_log after each retention run.

    deleted_from names the logical target ("audit_event", "incident", or
    "both"). executed_by is "system" for scheduler-driven runs; an admin UUID
    string for any future manually-triggered run.
    """

    deleted_count: int
    deleted_from: str
    deletion_date: datetime
    retention_period_days: int
    executed_by: str
```

### `JobResult` — `domain/value_objects.py`

```python
@dataclass(frozen=True)
class JobResult:
    """Summary returned by anonymise_old_ips and enforce_retention callables.

    affected_count is the number of rows that were (or would have been, in
    dry_run mode) modified or deleted. dry_run=True means no mutation
    occurred — the count is an estimate from a SELECT.
    """

    affected_count: int
    dry_run: bool
```

### `domain/events.py` — slice-local event type supplement

```python
from __future__ import annotations

from enum import StrEnum


class AuditLogAuditEventType(StrEnum):
    """Audit event types emitted by the audit_log slice's background jobs.

    These supplement the kernel AuditEventType enum without extending it.
    The kernel AuditLog port accepts any string; these constants ensure no
    raw string literals appear in job code and a rename is a single change.
    IP_ANONYMISED is written once per anonymised row; ARCHIVAL_DELETION is
    written once per enforce_retention execution.
    """

    IP_ANONYMISED = "IP_ANONYMISED"
    ARCHIVAL_DELETION = "ARCHIVAL_DELETION"
```

### `domain/exceptions.py`

```python
from __future__ import annotations


class AuditFilterValidationError(Exception):
    """Raised when an AuditFilter contains invalid parameter combinations.

    Example: date_from is later than date_to; limit is negative.
    The HTTP adapter maps this to HTTP 422.
    """
```

---

## Application

### Driving ports — `application/ports/driving.py`

```python
from __future__ import annotations

from typing import Protocol

from naruszenia.slices.audit_log.domain.projections import AuditEventView
from naruszenia.slices.audit_log.domain.value_objects import AuditFilter, JobResult


class ListAuditEvents(Protocol):
    """Driving port: return a filtered, paginated list of audit events.

    Raises:
        AuditFilterValidationError: if filter parameters are inconsistent.
    """

    async def __call__(self, *, filter: AuditFilter) -> tuple[list[AuditEventView], int]:
        """Return (events, total_count) for the given filter."""
        ...


class ExportAuditEvents(Protocol):
    """Driving port: return all audit events matching the filter as CSV bytes.

    The filter's limit and offset are ignored — the export is always
    unbounded. The caller (HTTP adapter) sets Content-Disposition.

    Raises:
        AuditFilterValidationError: if filter parameters are inconsistent.
    """

    async def __call__(self, *, filter: AuditFilter) -> bytes: ...


class AnonymiseOldIps(Protocol):
    """Driving port: scheduler-invokable callable for the IP anonymisation job.

    Parameters:
        now: the reference timestamp (injected so tests can freeze time).
        dry_run: if True, compute the affected-row count without mutating.

    Returns:
        JobResult with the count of rows affected (or would be affected).
    """

    async def __call__(self, *, now: "datetime", dry_run: bool = False) -> JobResult: ...


class EnforceRetention(Protocol):
    """Driving port: scheduler-invokable callable for the retention job.

    Parameters:
        now: the reference timestamp (injected so tests can freeze time).
        dry_run: if True, compute the deletion count without deleting.

    Returns:
        JobResult with the total rows deleted (or would be deleted).
    """

    async def __call__(self, *, now: "datetime", dry_run: bool = False) -> JobResult: ...
```

### Driven ports — `application/ports/driven.py`

```python
from __future__ import annotations

from datetime import datetime
from typing import Protocol

from naruszenia.slices.audit_log.domain.projections import AuditEventView
from naruszenia.slices.audit_log.domain.value_objects import (
    AuditFilter,
    DeletionLogEntry,
)


class AuditEventReader(Protocol):
    """Driven port: read-only access to the audit_event table.

    This slice owns this Protocol. It intentionally declares only the read
    methods it needs — Interface Segregation. The kernel AuditLog port
    (write path) is a separate, narrower Protocol owned by the kernel.
    """

    async def list(self, filter: AuditFilter) -> list[AuditEventView]:
        """Return audit events matching the filter, ordered by occurred_at DESC."""
        ...

    async def count(self, filter: AuditFilter) -> int:
        """Return the total count of rows matching the filter (for pagination)."""
        ...


class IpAnonymiser(Protocol):
    """Driven port: UPDATE actor_ip and reporter_ip columns to NULL.

    Executes UPDATE statements on audit_event and incident tables,
    setting IP columns to NULL (pure anonymisation per RODO Art. 4(5)).
    The caller supplies the grace period cutoff timestamp; this adapter
    applies the filter and performs the mutation. NULL is irreversible
    and non-identifying.
    """

    async def anonymise_audit_events(self, older_than: datetime) -> int:
        """Set audit_event.actor_ip = NULL for rows where occurred_at < older_than
        and actor_ip IS NOT NULL. Returns the count of rows updated."""
        ...

    async def anonymise_incidents(self, older_than: datetime) -> int:
        """Set incident.reporter_ip = NULL for rows where created_at < older_than
        and reporter_ip IS NOT NULL. Returns the count of rows updated."""
        ...


class RetentionEnforcer(Protocol):
    """Driven port: DELETE audit_event and incident rows beyond the retention window.

    Deletion order: audit_event rows first (FK SET NULL prevents constraint
    violations), then incident rows. The adapter returns the total deleted
    count across both tables.
    """

    async def delete_old_audit_events(self, older_than: datetime) -> int:
        """DELETE audit_event rows where occurred_at < older_than. Returns count."""
        ...

    async def delete_old_incidents(self, older_than: datetime) -> int:
        """DELETE incident rows where created_at < older_than and no audit_event
        references them (or after audit_events have been deleted). Returns count."""
        ...


class DeletionLogWriter(Protocol):
    """Driven port: INSERT one row into archival_deletion_log per retention run."""

    async def record(self, entry: DeletionLogEntry) -> None:
        """Persist the DeletionLogEntry to archival_deletion_log."""
        ...


class Clock(Protocol):
    """Driven port: returns the current UTC datetime.

    Replaceable with a fake in tests to freeze time without monkeypatching.
    """

    def now(self) -> datetime: ...
```

### Use cases

All use cases are factory functions returning callables. No inheritance. Dependencies are captured via closure.

#### `make_list_audit_events` — `application/use_cases/list_audit_events.py`

Factory: `(reader: AuditEventReader) -> ListAuditEvents`

The inner callable validates the filter (raises `AuditFilterValidationError` if `date_from > date_to` or `limit < 0`), then calls `reader.list(filter)` and `reader.count(filter)` in two awaits, and returns `(events, total)`.

#### `make_export_audit_events` — `application/use_cases/export_audit_events.py`

Factory: `(reader: AuditEventReader) -> ExportAuditEvents`

Builds an unbounded filter (limit=None, offset=None), calls `reader.list(filter)`, serialises the result rows to CSV bytes using the `csv` stdlib module, and returns the bytes. Column order: `id`, `event_type`, `actor_id`, `actor_ip`, `incident_id`, `occurred_at`, `payload`.

#### `make_anonymise_old_ips` — `application/use_cases/anonymise_old_ips.py`

Factory: `(anonymiser: IpAnonymiser, audit_log: AuditLog, policy: AnonymisationPolicy) -> AnonymiseOldIps`

The inner callable computes `cutoff = now - timedelta(hours=policy.grace_period_hours)`. If `dry_run=True`, returns a `JobResult` with the count from a SELECT (not implemented via anonymiser — the use case calls a hypothetical `count_stale_ips` helper or the adapters provide it). If `dry_run=False`, calls `anonymiser.anonymise_audit_events(cutoff)` and `anonymiser.anonymise_incidents(cutoff)`, sums the counts, writes one `IP_ANONYMISED` audit event via the kernel `AuditLog` port with `payload={"anonymised_count": total}`, and returns `JobResult(affected_count=total, dry_run=False)`.

**Anonymisation Strategy (PRD-035):** Both `audit_event.actor_ip` and `incident.reporter_ip` are set to `NULL` (not truncated to subnet). This satisfies RODO Art. 4(5) definition of anonymisation (irreversible transformation making data permanently non-identifying). NULL is deterministic, database-native, and leaves zero residual identifying information. Once NULLed, the IP cannot be recovered. This strategy is simpler than subnet truncation and is appropriate for a breach-reporting tool (the project niche is internal documentation, not forensic analysis).

#### `make_enforce_retention` — `application/use_cases/enforce_retention.py`

Factory: `(enforcer: RetentionEnforcer, log_writer: DeletionLogWriter, audit_log: AuditLog, policy: RetentionPolicy) -> EnforceRetention`

The inner callable computes `cutoff = now - timedelta(days=policy.max_age_days)`. If `dry_run=True`, estimates the count from a SELECT and returns early. If `dry_run=False`:

1. Calls `enforcer.delete_old_audit_events(cutoff)` → `audit_deleted`.
2. Calls `enforcer.delete_old_incidents(cutoff)` → `incident_deleted`.
3. Writes `DeletionLogEntry(deleted_count=audit_deleted+incident_deleted, deleted_from="audit_event+incident", deletion_date=now, retention_period_days=policy.max_age_days, executed_by="system")` via `log_writer.record(entry)`.
4. Writes one `ARCHIVAL_DELETION` audit event via the kernel `AuditLog` port with `payload={"deleted_count": total, "cutoff": cutoff.isoformat()}`.
5. Returns `JobResult(affected_count=total, dry_run=False)`.

---

## Adapters

### Driving HTTP adapter — `adapters/driving/http_audit_log.py`

```
APIRouter(prefix="/api/audit-events", tags=["audit-log"])
```

Two endpoints. Both require a valid JWT bearer token; the `require_admin` dependency (from the kernel security helpers, wired by composition) is applied at the router level.

**`GET /api/audit-events`**

- Query parameters: `event_type: str | None`, `incident_id: UUID | None`, `actor_id: UUID | None`, `date_from: datetime | None`, `date_to: datetime | None`, `limit: int = 50` (max 200), `offset: int = 0`.
- Pydantic response model `AuditEventListResponse`: `{ "items": [...], "total": int, "limit": int, "offset": int }`.
- Each item: `AuditEventItemResponse` (Pydantic BaseModel, `extra="forbid"`).
- On `AuditFilterValidationError` → HTTP 422.
- Mass-assignment guard: query params validated via a Pydantic `AuditQueryParams` model with `model_config = {"extra": "forbid"}`.

**`GET /api/audit-events.csv`**

- Same query parameters as the list endpoint (pagination ignored server-side for export).
- Returns `Response(content=csv_bytes, media_type="text/csv")` with header `Content-Disposition: attachment; filename="audit-events.csv"`.
- On `AuditFilterValidationError` → HTTP 422.

### Driven SQLAlchemy adapters

#### `SqlalchemyAuditEventReader` — `adapters/driven/sqlalchemy_audit_event_reader.py`

Frozen dataclass holding `session: AsyncSession`. Queries `audit_event` table (already in `base_metadata`) via `select(...).where(...).order_by(audit_event_table.c.occurred_at.desc()).limit(...).offset(...)`. Maps raw rows to `AuditEventView` instances.

#### `SqlalchemyIpAnonymiser` — `adapters/driven/sqlalchemy_ip_anonymiser.py`

Frozen dataclass holding `session: AsyncSession`. Executes two UPDATE statements that set IPs to NULL (pure anonymisation per PRD-035, satisfying RODO Art. 4(5)):

```sql
UPDATE audit_event SET actor_ip = NULL
WHERE occurred_at < :cutoff AND actor_ip IS NOT NULL;

UPDATE incident SET reporter_ip = NULL
WHERE created_at < :cutoff AND reporter_ip IS NOT NULL;
```

Returns the SQLAlchemy `rowcount` from each statement. NULL is irreversible and leaves no identifying information.

#### `SqlalchemyRetentionEnforcer` — `adapters/driven/sqlalchemy_retention_enforcer.py`

Frozen dataclass holding `session: AsyncSession`. Executes DELETE statements:

```sql
DELETE FROM audit_event WHERE occurred_at < :cutoff;
DELETE FROM incident WHERE created_at < :cutoff;
```

Audit events are deleted first (FK from audit_event to incident is `ON DELETE SET NULL`, so deleting audit events before incidents avoids FK constraint issues when incident rows are then deleted).

#### `SqlalchemyDeletionLogWriter` — `adapters/driven/sqlalchemy_deletion_log_writer.py`

Frozen dataclass holding `session: AsyncSession`. Inserts one row into `archival_deletion_log` per `record()` call. Never deletes or updates rows in this table.

#### `UtcClock` — `adapters/driven/utc_clock.py`

```python
from datetime import UTC, datetime
from dataclasses import dataclass

@dataclass(frozen=True)
class UtcClock:
    """Clock adapter returning datetime.now(UTC). Injected so tests can freeze time."""

    def now(self) -> datetime:
        """Return the current UTC datetime."""
        return datetime.now(tz=UTC)
```

---

## New DDL — `archival_deletion_log`

Alembic migration file: `backend/alembic/versions/<timestamp>_add_archival_deletion_log.py`

```sql
CREATE TABLE archival_deletion_log (
    id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    deleted_count        INTEGER NOT NULL,
    deleted_from         TEXT NOT NULL,           -- e.g. "audit_event+incident"
    deletion_date        TIMESTAMPTZ NOT NULL,
    retention_period_days INTEGER NOT NULL,
    executed_by          TEXT NOT NULL             -- "system" or admin UUID string
);

CREATE INDEX idx_archival_deletion_log_date ON archival_deletion_log (deletion_date DESC);
```

**Design rationale:** `archival_deletion_log` is intentionally **not** a foreign key back to `audit_event` or `incident` (those rows will have been deleted). `executed_by` is a plain `TEXT` column rather than an FK to `admin_user` so that system-triggered runs (`"system"`) are representable without a sentinel admin user row.

**Immutability enforcement:** No API endpoint (now or in future) will expose UPDATE or DELETE for this table. The `DeletionLogWriter` protocol has only `record()` — no erase method. The SQLAlchemy adapter has no `delete` method. This satisfies the "archival table is append-only" requirement from PRD-025.

---

## OWASP coverage

| OWASP | Coverage in this slice |
|---|---|
| A01 Broken Access Control | Both HTTP endpoints require JWT admin token via `require_admin` dependency. No public access to audit data. |
| A03 SQL Injection | All queries use SQLAlchemy parameterised statements — no raw SQL string concatenation. |
| A04 Insecure Design | The slice exposes no mutation path via API. Background jobs are the only mutation actors, and they write to `archival_deletion_log`, making every deletion traceable. |
| A08 Software/Data Integrity | Every `enforce_retention` run writes one `archival_deletion_log` row + one `ARCHIVAL_DELETION` audit event. It is impossible to delete incident data without leaving a verifiable record. |
| A09 Security Logging | The slice itself is the audit log read surface; its job callables generate audit events upon completion, ensuring the cleanup operations are themselves logged. |

---

## Decision log

### 1. Why a separate slice for audit log reading, instead of a sub-module of the kernel?

The kernel (`naruszenia.kernel.observability`) owns the `AuditLog` write port and the `audit_event` SQLAlchemy table mapping. That's correct: writing audit events is a cross-cutting concern used by all slices. But **reading** audit events is a user-facing capability (admin views the log, exports it, supervisory authority inspects it) that belongs in a slice — it has HTTP endpoints, pagination logic, CSV serialisation, and its own driving/driven Protocols. Embedding this in the kernel would violate the architecture rule that the kernel contains no domain logic and no HTTP routers. A separate slice maintains the clean kernel boundary and is independently testable.

### 2. Why no DELETE or PATCH endpoint for audit events?

PRD-019 and PRD-020 require the audit log to be immutable and read-only. Exposing a DELETE or PATCH endpoint — even admin-only — would mean the DPO could tamper with the evidence register before a supervisory authority inspection. RODO Art. 32 requires "appropriate technical and organisational measures" to ensure data integrity. A no-mutation API surface, enforced by the absence of routes rather than by access-control rules (which can be misconfigured), is the stronger guarantee. If a row must be corrected, it must be done via a database migration with documented justification — that is intentional friction.

### 3. Why `archival_deletion_log` instead of soft-deleting incidents?

Soft-delete (adding a `deleted_at` column to `incident`) would preserve the data in the database and require all queries to filter out soft-deleted rows — creating ongoing risk that a query forgets the filter and leaks deleted data. RODO Art. 5 (1)(e) requires storage limitation: data must be **erased** when the retention period expires, not merely hidden. Hard deletion with an archival log satisfies both storage limitation (data is gone) and accountability (log proves when and how many rows were deleted, satisfying Art. 33 (5) register requirements for deleted entries).

### 4. Why is the grace period 72 hours and not configurable per event type?

PRD-016 cites RODO Art. 5 data minimisation as the source requirement. The 72-hour threshold aligns with the Art. 33 notification deadline: once 72 hours have passed, the IP is no longer needed to correlate the report with external submission evidence. Making the grace period per-event-type would require the anonymisation job to join on event metadata — significant added complexity with no regulatory requirement. The `AnonymisationPolicy` value object (`grace_period_hours: int = 72`) makes the threshold visible and overridable by the composition root if a future PRD narrows or extends it, without embedding per-event logic in the domain.

### 5. How does this slice avoid a race condition with the incident-intake slice when anonymising an in-flight write?

The `anonymise_old_ips` job operates with a `cutoff = now - 72h` timestamp. A row being written **right now** by intake has `occurred_at ≈ now`, which is far newer than the cutoff. The UPDATE WHERE clause is `occurred_at < cutoff AND actor_ip IS NOT NULL` — a row in the middle of being inserted will either not yet exist (safe) or will have `occurred_at` well within the grace period (safe). There is no window where a freshly-written row could be anonymised: the cutoff is always at least 72 hours in the past. PostgreSQL's MVCC also ensures the UPDATE does not see rows whose INSERT transaction has not yet committed. No explicit locking is required.
