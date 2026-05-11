# Tasks: slice-audit-log

Ordered by hexagonal layer. Implement domain first, then ports, then use cases,
then adapters (driven before driving), then migration, then tests.
Run `/precommit` after each group of checkboxes.

---

## 1 — Domain layer

- [x] Create `backend/src/naruszenia/slices/audit_log/__init__.py` (empty module marker)
- [x] Create `backend/src/naruszenia/slices/audit_log/domain/__init__.py` (empty)
- [x] Implement `backend/src/naruszenia/slices/audit_log/domain/projections.py`
  - [ ] `AuditEventView` frozen dataclass: `id: UUID`, `event_type: str`, `actor_id: UUID | None`, `actor_ip: str | None`, `incident_id: UUID | None`, `payload: dict | None`, `occurred_at: datetime`
  - [ ] Full docstring; `from __future__ import annotations` at top; all fields type-annotated
- [x] Implement `backend/src/naruszenia/slices/audit_log/domain/value_objects.py`
  - [ ] `AuditFilter` frozen dataclass with all optional filter fields and pagination defaults (`limit=50`, `offset=0`)
  - [ ] `RetentionPolicy` frozen dataclass: `max_age_days: int = 365`
  - [ ] `AnonymisationPolicy` frozen dataclass: `grace_period_hours: int = 72`
  - [ ] `DeletionLogEntry` frozen dataclass: `deleted_count: int`, `deleted_from: str`, `deletion_date: datetime`, `retention_period_days: int`, `executed_by: str`
  - [ ] `JobResult` frozen dataclass: `affected_count: int`, `dry_run: bool`
  - [ ] Docstring on each value object explaining its responsibility
- [x] Implement `backend/src/naruszenia/slices/audit_log/domain/events.py`
  - [ ] `AuditLogAuditEventType(StrEnum)` with `IP_ANONYMISED = "IP_ANONYMISED"` and `ARCHIVAL_DELETION = "ARCHIVAL_DELETION"`
  - [ ] Docstring explaining these are slice-local constants supplementing kernel `AuditEventType` — not extending the kernel enum
- [x] Implement `backend/src/naruszenia/slices/audit_log/domain/exceptions.py`
  - [ ] `AuditFilterValidationError(Exception)` — raised when filter params are invalid (e.g. `date_from > date_to`, `limit < 0`)
  - [ ] Docstring noting the HTTP adapter maps this to HTTP 422

---

## 2 — Ports layer

- [x] Create `backend/src/naruszenia/slices/audit_log/application/__init__.py` (empty)
- [x] Create `backend/src/naruszenia/slices/audit_log/application/ports/__init__.py` (empty)
- [x] Implement `backend/src/naruszenia/slices/audit_log/application/ports/driving.py`
  - [ ] `ListAuditEvents(Protocol)` — `async def __call__(self, *, filter: AuditFilter) -> tuple[list[AuditEventView], int]`
  - [ ] `ExportAuditEvents(Protocol)` — `async def __call__(self, *, filter: AuditFilter) -> bytes`
  - [ ] `AnonymiseOldIps(Protocol)` — `async def __call__(self, *, now: datetime, dry_run: bool = False) -> JobResult`
  - [ ] `EnforceRetention(Protocol)` — `async def __call__(self, *, now: datetime, dry_run: bool = False) -> JobResult`
  - [ ] Verify: no `abc.ABC`, no `abstractmethod` — `Protocol` only; full docstrings
- [x] Implement `backend/src/naruszenia/slices/audit_log/application/ports/driven.py`
  - [ ] `AuditEventReader(Protocol)`: `async def list(self, filter: AuditFilter) -> list[AuditEventView]` and `async def count(self, filter: AuditFilter) -> int`
  - [ ] `IpAnonymiser(Protocol)`: `async def anonymise_audit_events(self, older_than: datetime) -> int` and `async def anonymise_incidents(self, older_than: datetime) -> int`
  - [ ] `RetentionEnforcer(Protocol)`: `async def delete_old_audit_events(self, older_than: datetime) -> int` and `async def delete_old_incidents(self, older_than: datetime) -> int`
  - [ ] `DeletionLogWriter(Protocol)`: `async def record(self, entry: DeletionLogEntry) -> None`
  - [ ] `Clock(Protocol)`: `def now(self) -> datetime`
  - [ ] Docstrings on all Protocols and methods; verify no cross-slice imports

---

## 3 — Use cases layer

- [x] Create `backend/src/naruszenia/slices/audit_log/application/use_cases/__init__.py` (empty)
- [x] Implement `backend/src/naruszenia/slices/audit_log/application/use_cases/list_audit_events.py`
  - [ ] `make_list_audit_events(*, reader: AuditEventReader) -> ListAuditEvents`
  - [ ] Inner callable validates filter (raises `AuditFilterValidationError` if `date_from > date_to` or `limit < 0`)
  - [ ] Calls `reader.list(filter)` and `reader.count(filter)` and returns `(events, total)`
  - [ ] Full factory docstring and inner function docstring
- [x] Implement `backend/src/naruszenia/slices/audit_log/application/use_cases/export_audit_events.py`
  - [ ] `make_export_audit_events(*, reader: AuditEventReader) -> ExportAuditEvents`
  - [ ] Inner callable builds unbounded filter (limit=None, offset=None), calls `reader.list(filter)`, serialises to CSV bytes using `csv` stdlib module
  - [ ] Column order: `id`, `event_type`, `actor_id`, `actor_ip`, `incident_id`, `occurred_at`, `payload`
  - [ ] Returns `bytes`; no I/O — uses `io.StringIO` intermediary
- [x] Implement `backend/src/naruszenia/slices/audit_log/application/use_cases/anonymise_old_ips.py`
  - [ ] `make_anonymise_old_ips(*, anonymiser: IpAnonymiser, audit_log: AuditLog, policy: AnonymisationPolicy) -> AnonymiseOldIps`
  - [ ] Compute `cutoff = now - timedelta(hours=policy.grace_period_hours)`
  - [ ] `dry_run=True` path: return `JobResult` with estimated count (SELECT COUNT) without updating
  - [ ] `dry_run=False` path: call both `anonymiser.anonymise_audit_events(cutoff)` and `anonymiser.anonymise_incidents(cutoff)`, sum counts
  - [ ] Write one `IP_ANONYMISED` `AuditEntry` via the kernel `AuditLog.append` with `payload={"anonymised_count": total}` when `dry_run=False`
  - [ ] Return `JobResult(affected_count=total, dry_run=dry_run)`
- [x] Implement `backend/src/naruszenia/slices/audit_log/application/use_cases/enforce_retention.py`
  - [ ] `make_enforce_retention(*, enforcer: RetentionEnforcer, log_writer: DeletionLogWriter, audit_log: AuditLog, policy: RetentionPolicy) -> EnforceRetention`
  - [ ] Compute `cutoff = now - timedelta(days=policy.max_age_days)`
  - [ ] `dry_run=True` path: estimate deletion count and return early without deleting or writing to archival log
  - [ ] `dry_run=False` path:
    - [ ] Call `enforcer.delete_old_audit_events(cutoff)` → `audit_deleted`
    - [ ] Call `enforcer.delete_old_incidents(cutoff)` → `incident_deleted`
    - [ ] Build `DeletionLogEntry(deleted_count=total, deleted_from="audit_event+incident", deletion_date=now, retention_period_days=policy.max_age_days, executed_by="system")`
    - [ ] Call `log_writer.record(entry)`
    - [ ] Write one `ARCHIVAL_DELETION` `AuditEntry` via kernel `AuditLog.append` with `payload={"deleted_count": total, "cutoff": cutoff.isoformat()}`
  - [ ] Return `JobResult(affected_count=total, dry_run=dry_run)`

---

## 4 — Driven SQLAlchemy adapters

- [x] Create `backend/src/naruszenia/slices/audit_log/adapters/__init__.py` (empty)
- [x] Create `backend/src/naruszenia/slices/audit_log/adapters/driven/__init__.py` (empty)
- [x] Implement `backend/src/naruszenia/slices/audit_log/adapters/driven/sqlalchemy_audit_event_reader.py`
  - [ ] `SqlalchemyAuditEventReader` frozen dataclass holding `session: AsyncSession`
  - [ ] `list(filter)`: SELECT from `audit_event` with WHERE clauses for each non-None filter field, ORDER BY `occurred_at DESC`, LIMIT, OFFSET; map rows to `AuditEventView`
  - [ ] `count(filter)`: same WHERE clauses without LIMIT/OFFSET; returns `int`
  - [ ] No cross-slice imports; uses `audit_event_table` from `naruszenia.kernel.observability.models`
  - [ ] Full type annotations and docstrings; no inheritance from any base repository class
- [x] Implement `backend/src/naruszenia/slices/audit_log/adapters/driven/sqlalchemy_ip_anonymiser.py`
  - [ ] `SqlalchemyIpAnonymiser` frozen dataclass holding `session: AsyncSession`
  - [ ] `anonymise_audit_events(older_than)`: `UPDATE audit_event SET actor_ip = NULL WHERE occurred_at < :older_than AND actor_ip IS NOT NULL`; return `rowcount`
  - [ ] `anonymise_incidents(older_than)`: `UPDATE incident SET reporter_ip = NULL WHERE created_at < :older_than AND reporter_ip IS NOT NULL`; return `rowcount`
  - [ ] Use SQLAlchemy `update()` core expression — no raw SQL string concatenation
  - [ ] Full type annotations and docstrings
- [x] Implement `backend/src/naruszenia/slices/audit_log/adapters/driven/sqlalchemy_retention_enforcer.py`
  - [ ] `SqlalchemyRetentionEnforcer` frozen dataclass holding `session: AsyncSession`
  - [ ] `delete_old_audit_events(older_than)`: `DELETE FROM audit_event WHERE occurred_at < :older_than`; return `rowcount`
  - [ ] `delete_old_incidents(older_than)`: `DELETE FROM incident WHERE created_at < :older_than`; return `rowcount`
  - [ ] Audit events deleted first (FK `ON DELETE SET NULL` means incident deletion is safe afterwards)
  - [ ] Full type annotations and docstrings
- [x] Implement `backend/src/naruszenia/slices/audit_log/adapters/driven/sqlalchemy_deletion_log_writer.py`
  - [ ] `SqlalchemyDeletionLogWriter` frozen dataclass holding `session: AsyncSession`
  - [ ] Define `archival_deletion_log` SQLAlchemy `Table` using `naruszenia.kernel.persistence.base_metadata.metadata`
  - [ ] Columns: `id` (UUID PK, server_default `gen_random_uuid()`), `deleted_count` (Integer NOT NULL), `deleted_from` (Text NOT NULL), `deletion_date` (TIMESTAMPTZ NOT NULL), `retention_period_days` (Integer NOT NULL), `executed_by` (Text NOT NULL)
  - [ ] `record(entry)`: INSERT one row; no UPDATE or DELETE method on this adapter
  - [ ] Full type annotations and docstrings
- [x] Implement `backend/src/naruszenia/slices/audit_log/adapters/driven/utc_clock.py`
  - [ ] `UtcClock` frozen dataclass; `def now(self) -> datetime: return datetime.now(tz=UTC)`
  - [ ] Docstring explaining the purpose (injectable for test time-freezing)

---

## 5 — Driving HTTP adapter

- [x] Create `backend/src/naruszenia/slices/audit_log/adapters/driving/__init__.py` (empty)
- [x] Implement `backend/src/naruszenia/slices/audit_log/adapters/driving/http_audit_log.py`
  - [ ] `APIRouter(prefix="/api/audit-events", tags=["audit-log"])`
  - [ ] Pydantic `AuditQueryParams(BaseModel)` for query parameters: `event_type: str | None = None`, `incident_id: UUID | None = None`, `actor_id: UUID | None = None`, `date_from: datetime | None = None`, `date_to: datetime | None = None`, `limit: int = Field(default=50, ge=1, le=200)`, `offset: int = Field(default=0, ge=0)`; `model_config = {"extra": "forbid"}`
  - [ ] Pydantic `AuditEventItemResponse(BaseModel)` mirroring `AuditEventView` fields; `model_config = {"extra": "forbid"}`
  - [ ] Pydantic `AuditEventListResponse(BaseModel)`: `items: list[AuditEventItemResponse]`, `total: int`, `limit: int`, `offset: int`
  - [ ] `GET /` endpoint (resolves to `/api/audit-events`):
    - [ ] Requires `require_admin` JWT dependency (injected from composition)
    - [ ] Accepts `AuditQueryParams` as `Depends` query params
    - [ ] Builds `AuditFilter` from query params; calls `ListAuditEvents` use case
    - [ ] On `AuditFilterValidationError` → HTTP 422 with descriptive detail
    - [ ] Returns `AuditEventListResponse`
    - [ ] OpenAPI `summary` and `description` fields filled in
  - [ ] `GET /csv` endpoint (resolves to `/api/audit-events.csv`):
    - [ ] Requires `require_admin` JWT dependency
    - [ ] Accepts same `AuditQueryParams` (pagination ignored server-side for export)
    - [ ] Calls `ExportAuditEvents` use case; returns `Response(content=csv_bytes, media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="audit-events.csv"'})`
    - [ ] On `AuditFilterValidationError` → HTTP 422
    - [ ] OpenAPI `summary` and `description` filled in
  - [ ] Verify: no direct import of `composition.py`; use-case dependencies injected via `Depends`
  - [ ] Full module docstring

---

## 6 — Alembic migration

- [x] Generate migration: `cd backend && uv run alembic revision --autogenerate -m "add_archival_deletion_log"`
- [x] Review generated file — verify:
  - [ ] `archival_deletion_log` table created with all required columns (`id` UUID PK, `deleted_count` INTEGER NOT NULL, `deleted_from` TEXT NOT NULL, `deletion_date` TIMESTAMPTZ NOT NULL, `retention_period_days` INTEGER NOT NULL, `executed_by` TEXT NOT NULL)
  - [ ] No FK to `audit_event` or `incident` (those rows will have been deleted)
  - [ ] `idx_archival_deletion_log_date` index created on `deletion_date DESC`
  - [ ] `downgrade()` drops the table and index cleanly
- [x] Apply migration against the dev database: `uv run alembic upgrade head`
- [x] Verify `alembic check` reports no pending autogenerate changes

---

## 7 — Unit tests (layers 1 + 2)

- [x] Create `backend/tests/slices/audit_log/__init__.py`
- [x] Create `backend/tests/slices/audit_log/unit/__init__.py`
- [x] Implement `backend/tests/slices/audit_log/unit/test_domain_value_objects.py`
  - [ ] `AuditFilter` is immutable (frozen dataclass — mutation raises `FrozenInstanceError`)
  - [ ] `RetentionPolicy` defaults to `max_age_days=365`
  - [ ] `AnonymisationPolicy` defaults to `grace_period_hours=72`
  - [ ] `JobResult` with `dry_run=True` stores `True`
- [x] Implement `backend/tests/slices/audit_log/unit/test_list_audit_events_use_case.py`
  - [ ] `FakeAuditEventReader` (list-backed, satisfies Protocol)
  - [ ] Happy path: returns events and total count from fake reader
  - [ ] `date_from > date_to` raises `AuditFilterValidationError`
  - [ ] Negative limit raises `AuditFilterValidationError`
  - [ ] Empty result when fake reader returns no rows
- [x] Implement `backend/tests/slices/audit_log/unit/test_export_audit_events_use_case.py`
  - [ ] Returns `bytes` with correct CSV header row
  - [ ] CSV row count matches event count from fake reader
  - [ ] CSV uses pagination-independent query (limit=None, offset=None passed to reader)
- [x] Implement `backend/tests/slices/audit_log/unit/test_anonymise_old_ips_use_case.py`
  - [ ] `FakeIpAnonymiser` (counter-backed, satisfies Protocol)
  - [ ] `FakeAuditLog` (list-backed, satisfies Protocol)
  - [ ] `dry_run=False` calls `anonymise_audit_events` and `anonymise_incidents`; writes `IP_ANONYMISED` event; returns `JobResult(dry_run=False)`
  - [ ] `dry_run=True` does NOT call anonymiser methods; writes NO audit event; returns `JobResult(dry_run=True)`
  - [ ] Cutoff computed as `now - 72h` (verified by inspecting argument passed to fake)
  - [ ] Zero-rows case: `IP_ANONYMISED` still written with `affected_count=0` when `dry_run=False`
- [x] Implement `backend/tests/slices/audit_log/unit/test_enforce_retention_use_case.py`
  - [ ] `FakeRetentionEnforcer` (counter-backed, satisfies Protocol)
  - [ ] `FakeDeletionLogWriter` (list-backed, satisfies Protocol)
  - [ ] `FakeAuditLog` (list-backed)
  - [ ] `dry_run=False`: calls enforcer methods; writes `DeletionLogEntry` via log_writer; writes `ARCHIVAL_DELETION` event; returns `JobResult(dry_run=False)`
  - [ ] `dry_run=True`: does NOT call enforcer or log_writer; does NOT write audit event; returns `JobResult(dry_run=True)`
  - [ ] Cutoff computed as `now - 365 days` (verified by fake)
  - [ ] `executed_by` in `DeletionLogEntry` equals `"system"` for scheduled invocation

---

## 8 — Integration tests (layer 3)

- [x] Create `backend/tests/slices/audit_log/integration/__init__.py`
- [x] Implement `backend/tests/slices/audit_log/integration/test_sqlalchemy_audit_event_reader.py`
  - [ ] Mark with `@pytest.mark.integration`
  - [ ] `list` returns empty list when no rows match filter
  - [ ] `list` returns correct rows when event_type filter applied
  - [ ] `list` returns rows ordered by `occurred_at DESC`
  - [ ] `count` returns correct total independent of limit/offset
  - [ ] Date range filter excludes rows outside bounds
- [x] Implement `backend/tests/slices/audit_log/integration/test_sqlalchemy_ip_anonymiser.py`
  - [ ] Mark with `@pytest.mark.integration`
  - [ ] `anonymise_audit_events` sets `actor_ip = NULL` for rows older than cutoff; returns updated count
  - [ ] `anonymise_audit_events` does not modify rows newer than cutoff
  - [ ] `anonymise_incidents` sets `reporter_ip = NULL` for rows older than cutoff; returns updated count
  - [ ] Idempotent: running twice on already-null rows returns `rowcount = 0` on second run
- [x] Implement `backend/tests/slices/audit_log/integration/test_sqlalchemy_retention_enforcer.py`
  - [ ] Mark with `@pytest.mark.integration`
  - [ ] `delete_old_audit_events` removes rows older than cutoff; returns correct count
  - [ ] `delete_old_audit_events` does not remove rows newer than cutoff
  - [ ] `delete_old_incidents` removes rows older than cutoff after audit events deleted
  - [ ] `delete_old_incidents` does not affect rows with recent `created_at`
- [x] Implement `backend/tests/slices/audit_log/integration/test_sqlalchemy_deletion_log_writer.py`
  - [ ] Mark with `@pytest.mark.integration`
  - [ ] `record` inserts one row into `archival_deletion_log`
  - [ ] Second `record` call inserts a second row (append-only; no overwrite)
  - [ ] Row fields match the `DeletionLogEntry` passed in

---

## 9 — BDD tests (layer 6)

- [x] Create `backend/tests/bdd/features/audit_log.feature` — translate all 14 scenarios from `specs/audit-log.md` verbatim into Gherkin syntax
  - [ ] Preserve all `@PRD-###` and `@backend` tags on each scenario
  - [ ] Use `Background:` for common setup steps (admin JWT, seed data)
- [x] Create `backend/tests/bdd/steps/audit_log_steps.py` — step definitions for every Given/When/Then step
  - [ ] Use `pytest-bdd` `given`, `when`, `then` decorators
  - [ ] Steps needing DB: use integration test session factory
  - [ ] Steps checking CSV: parse bytes as `io.StringIO` and count rows
  - [ ] Steps checking archival log: direct DB query, not via HTTP endpoint
- [x] Create `backend/tests/bdd/test_audit_log_bdd.py` — `pytest-bdd` scenario bindings
- [x] Verify: `uv run pytest -m bdd -k audit_log` passes all 14 scenarios

---

## 10 — Acceptance tests (layer 5)

- [x] Create `backend/tests/slices/audit_log/acceptance/__init__.py`
- [x] Implement `backend/tests/slices/audit_log/acceptance/test_audit_log_acceptance.py`
  - [ ] Module docstring: `"""Acceptance tests for audit log read endpoints and lifecycle jobs. Covers: PRD-016, PRD-019, PRD-020, PRD-025."""`
  - [ ] Mark with `@pytest.mark.acceptance`
  - [ ] Happy-path list: seed 5 audit events → `GET /api/audit-events` → 200 with correct total
  - [ ] CSV export: seed 3 events → `GET /api/audit-events.csv` → 200, `text/csv`, 3 data rows
  - [ ] Unauthenticated list: no JWT → `GET /api/audit-events` → 401
  - [ ] Anonymisation: seed event with stale IP → run job → verify IP nulled in DB
  - [ ] Retention: seed old incident + events → run job → verify deleted + `archival_deletion_log` row
  - [ ] Immutability: verify DELETE `/api/audit-events/<id>` → 404, PATCH → 404

---

## 11 — Pre-commit verification

- [x] Run `uv run ruff check backend/src/naruszenia/slices/audit_log/` — no errors
- [x] Run `uv run ruff format backend/src/naruszenia/slices/audit_log/` — no changes
- [x] Run `uv run mypy --strict backend/src/naruszenia/slices/audit_log/` — no errors
- [x] Run `uv run lint-imports` — no violations (audit_log slice does not import other slices or `naruszenia.app`)
- [x] Run `uv run pytest -m architecture` — passes (inheritance allowlist, dependency rules)
- [x] Run `uv run pytest tests/slices/audit_log/unit/` — all unit tests pass
- [x] Run `uv run pytest -m integration -k audit_log` — all integration tests pass
- [x] Run `uv run pytest -m bdd -k audit_log` — all 14 BDD scenarios pass
- [x] Run `uv run pytest -m acceptance -k audit_log` — acceptance test passes
- [x] Run `uv run python scripts/check_acceptance_coverage.py` — PRD-016, PRD-019, PRD-020, PRD-025 covered; no orphans or dangling references
- [x] File new PRD entries for PRD-GAP-AL-01 through PRD-GAP-AL-03 (see proposal.md "PRD gaps flagged") if the DPO use-case is confirmed before archiving
  - Note: PRD-GAP-AL-04 closed by PRD-035 (IP anonymisation strategy = NULL)
