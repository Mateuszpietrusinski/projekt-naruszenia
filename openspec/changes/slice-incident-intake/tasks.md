# Tasks: slice-incident-intake

Implementation checklist for the `slice-builder` agent. Work through groups in order — each group depends on the one above it. Mark `[x]` when done.

---

## Group 1 — Domain layer (pure, no I/O)

- [ ] 1.1 Create `backend/src/naruszenia/slices/incident_intake/__init__.py` with module docstring.
- [ ] 1.2 Create `backend/src/naruszenia/slices/incident_intake/domain/__init__.py`.
- [ ] 1.3 Implement `enums.py` — all nine enums from `design.md`: `ReportType`, `ReportStatus`, `ReporterRole`, `BreachType`, `BreachCause`, `DetectionSource`, `PersonCategory`, `DataCategory`, `RiskLevel`, `PotentialConsequence`. Every class must have a docstring citing the source (schema-formularza.md §2).
- [ ] 1.4 Implement `entities.py` — `IncidentReport` frozen dataclass with all fields, types, and docstrings as specified in `design.md`. Confirm field-for-field parity with `schema-formularza.md §1` sections A–H, J.
- [ ] 1.5 Implement `risk_score.py` — `compute_risk_score(...)` pure function (ENISA DPC × EI × CB). Docstring must cite ENISA Severity Methodology.
- [ ] 1.6 Implement `events.py` — `IncidentSubmitted(DomainEvent)` frozen dataclass. Import `DomainEvent` from `naruszenia.kernel.shared_kernel.events` (not a local base class).
- [ ] 1.7 Implement `exceptions.py` — five domain exception classes: `IncidentValidationError`, `DelayJustificationMissing`, `BreachCauseDetailMissing`, `AnonymousReporterContactProvided`, `SubjectsNotificationReasonMissing`, `IdentifiedReporterFieldsMissing`.
- [ ] 1.8 Verify that `domain/` has zero imports from `adapters/`, `application/`, any other slice, or `naruszenia.app`. Run `uv run lint-imports` to confirm.

---

## Group 2 — Domain unit tests

- [ ] 2.1 Create `backend/tests/slices/incident_intake/__init__.py` (and parent `__init__.py` files if missing).
- [ ] 2.2 Create `backend/tests/slices/incident_intake/domain/test_entities.py`:
  - Test that `IncidentReport` is frozen (attempting mutation raises `FrozenInstanceError`).
  - Test that all enum fields accept valid enum members.
- [ ] 2.3 Create `backend/tests/slices/incident_intake/domain/test_risk_score.py`:
  - Test LOW path: contact data only, 5 persons, encrypted, no malice → `LOW`.
  - Test HIGH/VERY_HIGH path: HEALTH + 1500 persons, not encrypted, no malice → `HIGH` or `VERY_HIGH`.
  - Test VERY_HIGH path: CREDENTIALS + malicious + 20000 persons → `VERY_HIGH`.
  - Test "nieznana" count: does not crash; returns MEDIUM or above for HIGH sensitivity data.
  - Test that `children_involved=True` increases score relative to baseline.
- [ ] 2.4 Run `uv run pytest tests/slices/incident_intake/domain/` — all green before proceeding.

---

## Group 3 — Application layer (ports + use case)

- [ ] 3.1 Create `backend/src/naruszenia/slices/incident_intake/application/__init__.py`.
- [ ] 3.2 Create `backend/src/naruszenia/slices/incident_intake/application/ports/__init__.py`.
- [ ] 3.3 Implement `application/ports/driving.py`:
  - `IncidentSubmitResult` frozen dataclass (`public_id`, `status`, `computed_risk_level`).
  - `SubmitIncident` Protocol (callable: `NewIncidentRequest → IncidentSubmitResult`).
  - No imports from adapters or other slices.
- [ ] 3.4 Implement `application/ports/driven.py`:
  - `IncidentRepository` Protocol — `save(report) -> IncidentReport`, `next_sequence(year: int) -> int` (both async).
  - `EventPublisher` Protocol — `publish(event: DomainEvent) -> None`.
  - `Clock` Protocol — `now() -> Timestamp`.
  - Confirm: all three use `typing.Protocol`, not `abc.ABC`.
- [ ] 3.5 Create `backend/src/naruszenia/slices/incident_intake/application/use_cases/__init__.py`.
- [ ] 3.6 Implement `application/use_cases/submit_incident.py`:
  - `_SubmitIncidentUseCase` frozen dataclass composed of `repo`, `events`, `clock`.
  - `_validate_business_rules(request, now)` free function covering all five semantic checks (anonymous integrity, 72h rule, OTHER cause detail, subjects notification reason, identified fields completeness).
  - `make_submit_incident(repo, events, clock) -> _SubmitIncidentUseCase` factory function (public API).
  - Confirm: `_SubmitIncidentUseCase.__call__` is `async`.
  - Confirm: no direct import from `adapters/` or `naruszenia.app`.

---

## Group 4 — Application unit tests

- [ ] 4.1 Create `backend/tests/slices/incident_intake/application/test_submit_incident.py` using `FakeIncidentRepository`, `FakeEventPublisher`, `FakeClock` (in-test stub classes — no library).
- [ ] 4.2 Test happy path anonymous: valid anonymous payload → 201-equivalent result, `reporter_email=None`, `public_id` set, `IncidentSubmitted` published.
- [ ] 4.3 Test happy path identified: valid identified payload → `reporter_email` persisted.
- [ ] 4.4 Test `DelayJustificationMissing`: `incident_detected_date` 5 days ago, no `notification_delay_reason` → exception raised.
- [ ] 4.5 Test `BreachCauseDetailMissing`: `breach_cause=OTHER`, no `breach_cause_detail` → exception raised.
- [ ] 4.6 Test `AnonymousReporterContactProvided`: `reporter_anonymous=True` + `reporter_email` provided → exception raised.
- [ ] 4.7 Test `IdentifiedReporterFieldsMissing`: `reporter_anonymous=False` + missing `reporter_email` → exception raised.
- [ ] 4.8 Test `SubjectsNotificationReasonMissing`: `subjects_notified=False`, no reason → exception raised.
- [ ] 4.9 Test sequence increment: first submit → `public_id` ends with `-001`; second submit (fake repo increments seq) → ends with `-002`.
- [ ] 4.10 Test risk score integration: HEALTH data in payload → `computed_risk_level` in result is HIGH or VERY_HIGH.
- [ ] 4.11 Run `uv run pytest tests/slices/incident_intake/application/` — all green.

---

## Group 5 — Driven adapter: SQLAlchemy repository

- [ ] 5.1 Create `backend/src/naruszenia/slices/incident_intake/adapters/__init__.py`.
- [ ] 5.2 Create `backend/src/naruszenia/slices/incident_intake/adapters/driven/__init__.py`.
- [ ] 5.3 Implement `adapters/driven/sqlalchemy_incident_repository.py`:
  - `IncidentTable` — SQLAlchemy `Table` object (not a declarative ORM model class; use `Table(...)` from `sqlalchemy` metadata to avoid any base-class inheritance outside the allowlist). The table columns must exactly match the DDL skeleton in `design.md`.
  - `SqlAlchemyIncidentRepository` frozen dataclass holding an `async_sessionmaker` dependency.
  - Implements `save(report: IncidentReport) -> IncidentReport`: maps entity → row dict, executes INSERT, returns entity unchanged.
  - Implements `next_sequence(year: int) -> int`: SELECT COALESCE(MAX(seq), 0) + 1 FOR UPDATE scoped to year. Uses advisory lock via `SELECT pg_advisory_xact_lock(year)` to handle concurrent submits safely.
  - All DB access is async (`await session.execute(...)`).
  - `reporter_ip` stored as a string; PostgreSQL `INET` type is enforced by the column definition, not Python.
- [ ] 5.4 Verify: `SqlAlchemyIncidentRepository` satisfies the `IncidentRepository` Protocol structurally (mypy `--strict` check).

---

## Group 6 — Alembic migration

- [ ] 6.1 With the SQLAlchemy model in place, run:
  ```bash
  cd backend && uv run alembic revision --autogenerate -m "create incident table"
  ```
- [ ] 6.2 Open the generated migration file and review:
  - `breach_type`, `affected_person_categories`, `affected_data_categories`, `potential_consequences` must use `postgresql.ARRAY(String)` (not TEXT).
  - `reporter_ip` must use `postgresql.INET` type.
  - `report_date` and `declaration_date` must use `TIMESTAMP(timezone=True)`.
  - Confirm all four indexes from `design.md` DDL are present.
- [ ] 6.3 Run `uv run alembic upgrade head` against the development database. Verify with `psql` that the `incident` table exists with expected columns.
- [ ] 6.4 Run `uv run alembic downgrade -1` to verify `downgrade()` works cleanly.

---

## Group 7 — Adapter integration tests (SQLAlchemy against real PostgreSQL)

- [ ] 7.1 Create `backend/tests/slices/incident_intake/adapters/test_sqlalchemy_incident_repository.py` with `@pytest.mark.integration`.
- [ ] 7.2 Test `save()`: insert one report → row is retrievable by `report_id`; all fields round-trip correctly including ARRAY columns and TEXT count fields.
- [ ] 7.3 Test `next_sequence()`: first call for year 2099 → returns 1; second call → returns 2.
- [ ] 7.4 Test concurrent sequence: two async tasks call `next_sequence(2099)` simultaneously → each gets a distinct value (1 and 2 in some order, no duplicates).
- [ ] 7.5 Test `reporter_ip` null: after direct UPDATE `SET reporter_ip = NULL` the column accepts NULL (simulates the 72h anonymisation job).
- [ ] 7.6 Run `uv run pytest -m integration tests/slices/incident_intake/` — all green.

---

## Group 8 — Driving adapter: HTTP router

- [ ] 8.1 Create `backend/src/naruszenia/slices/incident_intake/adapters/driving/__init__.py`.
- [ ] 8.2 Implement `adapters/driving/http_incidents.py`:
  - `IncidentCreateRequest(BaseModel)` — full Pydantic request schema matching `design.md`. Field validators: `breach_type` list with `min_length=1`, `affected_persons_count_estimate` regex `^\d+$|^nieznana$`, all text lengths, email format for `reporter_email`/`dpo_email`/`controller_contact_email`.
  - `SubmitIncidentResponse(BaseModel)` — three fields: `public_id`, `status`, `computed_risk_level`.
  - `IntakeConfig` frozen dataclass — holds `rate_limit_per_minute: int`. Received from composition root, never reads env.
  - `make_incident_router(use_case: SubmitIncident, config: IntakeConfig, limiter: Limiter) -> APIRouter` factory function.
  - `POST /api/incidents` route: extracts `reporter_ip` from `request.client.host`; builds `NewIncidentRequest`; calls `use_case`; returns `SubmitIncidentResponse` with `status_code=201`.
  - `@limiter.limit(config.rate_limit_string)` decorator on the route.
  - Exception handler for `IncidentValidationError` → 422 JSON `{"detail": str(exc)}`.
  - Exception handler for `RateLimitExceeded` (slowapi) → 429 with `Retry-After: 60` header.
- [ ] 8.3 Confirm: `IncidentCreateRequest` does NOT include `report_id`, `public_id`, `report_date`, `status`, `declaration_date` (mass-assignment prevention — OWASP A05).
- [ ] 8.4 Confirm: `reporter_ip` is NOT in `IncidentCreateRequest` — it is extracted server-side from the HTTP request context only.

---

## Group 9 — HTTP adapter tests

- [ ] 9.1 Create `backend/tests/slices/incident_intake/adapters/test_http_incidents.py` using FastAPI `TestClient` and a fake use case.
- [ ] 9.2 Test 201 happy path: valid payload → 201 + `public_id` in response.
- [ ] 9.3 Test 422 on missing `breach_type`.
- [ ] 9.4 Test 422 on `affected_persons_count_estimate = "-1"`.
- [ ] 9.5 Test 422 on `consent_data_processing = false`.
- [ ] 9.6 Test 422 on `declaration_truthfulness = false`.
- [ ] 9.7 Test 422 from domain exception `BreachCauseDetailMissing` raised by fake use case → 422 with field hint.
- [ ] 9.8 Test 429: simulate `RateLimitExceeded` from limiter → 429 + `Retry-After` header present.
- [ ] 9.9 Test that `report_id` is absent from the 201 response body.
- [ ] 9.10 Test that `reporter_ip` is absent from the 201 response body.
- [ ] 9.11 Run `uv run pytest tests/slices/incident_intake/adapters/` — all green.

---

## Group 10 — BDD feature file and step definitions

- [ ] 10.1 Run `/bdd-from-spec slice-incident-intake` to generate:
  - `backend/tests/bdd/features/incident_intake.feature` — verbatim Gherkin from `specs/incident-intake.md`.
  - `backend/tests/bdd/steps/incident_intake_steps.py` — stub step definitions.
- [ ] 10.2 Implement all step definitions in `incident_intake_steps.py` using FastAPI `AsyncClient` against the full slice (use case + real or fake repository depending on test scope). Steps must be deterministic.
- [ ] 10.3 Verify every scenario in `specs/incident-intake.md` has a corresponding Gherkin block in the `.feature` file (23 scenarios total).
- [ ] 10.4 Verify every `@PRD-###` tag in the `.feature` file references a PRD that exists in `docs/prd.md`. File a `prd-keeper` task for any missing entries (see "PRD gaps to file" in `proposal.md`).
- [ ] 10.5 Run `uv run pytest -m bdd tests/bdd/features/incident_intake.feature` — all green.

---

## Group 11 — Acceptance test

- [ ] 11.1 Create `backend/tests/acceptance/test_incident_intake_acceptance.py` with `@pytest.mark.acceptance`.
- [ ] 11.2 Module docstring must list all covered PRDs: `Covers: PRD-001, PRD-002, PRD-003, PRD-004, PRD-005, PRD-013, PRD-016, PRD-017`.
- [ ] 11.3 Implement at minimum:
  - Anonymous submission end-to-end: POST → 201 → row in DB → audit event written.
  - Identified submission: POST → 201 → `reporter_email` stored.
  - Rate limit: 11 requests from same IP → 429.
  - ENISA scoring: HEALTH + 1500 persons → risk_level HIGH or VERY_HIGH.
- [ ] 11.4 Run `uv run pytest -m acceptance tests/acceptance/test_incident_intake_acceptance.py` — all green.
- [ ] 11.5 Run `uv run python scripts/check_acceptance_coverage.py` — no orphans, no dangling references for PRD-001 through PRD-005, PRD-013, PRD-016, PRD-017.

---

## Group 12 — Architecture conformance

- [ ] 12.1 Run `uv run pytest -m architecture` — no failures introduced by this slice.
- [ ] 12.2 Run `uv run lint-imports` — no import-linter contract violations.
- [ ] 12.3 Run `uv run mypy --strict src/naruszenia/slices/incident_intake/` — zero errors.
- [ ] 12.4 Run `uv run ruff check src/naruszenia/slices/incident_intake/` — zero lint errors.
- [ ] 12.5 Run `uv run ruff format --check src/naruszenia/slices/incident_intake/` — zero format drift.
- [ ] 12.6 Confirm the slice does NOT import from `naruszenia.app` or any other slice. Check with:
  ```bash
  grep -r "from naruszenia.app" backend/src/naruszenia/slices/incident_intake/
  grep -r "from naruszenia.slices" backend/src/naruszenia/slices/incident_intake/ | grep -v "incident_intake"
  ```
  Both commands must return no output.
- [ ] 12.7 Confirm `naruszenia.app.composition` is NOT modified by this change. The wiring task belongs to the `app-composition` OpenSpec change.

---

## Group 13 — Pre-commit gate and final verification

- [ ] 13.1 Stage all new files: `git add backend/src/naruszenia/slices/incident_intake/ backend/alembic/versions/ backend/tests/slices/incident_intake/ backend/tests/acceptance/test_incident_intake_acceptance.py backend/tests/bdd/features/incident_intake.feature backend/tests/bdd/steps/incident_intake_steps.py`.
- [ ] 13.2 Run `/precommit` — the full pre-commit suite (ruff + mypy + arch tests + import-linter + `pytest -m "not slow"`) must pass. Do NOT use `git commit --no-verify`.
- [ ] 13.3 If any hook fails, diagnose and fix; do NOT create a workaround. Create a NEW commit after fixing — do not amend.
- [ ] 13.4 Update this `tasks.md`: mark all completed tasks `[x]`.
- [ ] 13.5 Archive the OpenSpec change: update `openspec/project.md` to mark `slice-incident-intake` as `implemented`.
