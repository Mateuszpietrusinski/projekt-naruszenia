# Tasks: slice-admin-review

Numbered, checkbox list. Each task is scoped to approximately 30 minutes.
Organised by layer: domain → ports → use cases → SQLAlchemy adapters → HTTP adapter → migration → unit tests → integration tests → BDD translation → acceptance test → precommit.

**Scope boundary:** This change touches ONLY `backend/src/naruszenia/slices/admin_review/`, `backend/tests/` (unit/integration/bdd/acceptance sub-paths for this slice), and one Alembic migration. Do NOT touch `backend/src/naruszenia/app/composition.py` — that is Wave 5.

---

## Layer 1: Slice scaffold

- [ ] 1. Create directory tree: `slices/admin_review/domain/`, `application/ports/`, `application/use_cases/`, `adapters/driving/`, `adapters/driven/`. Add `__init__.py` in each.

---

## Layer 2: Domain — value objects

- [ ] 2. Implement `domain/value_objects.py`: `IncidentStatus` (StrEnum, 7 values), `RiskLevel` (StrEnum, 4 values), `AdminId` (frozen dataclass wrapping UUID), `Pagination` (frozen dataclass, validates 1≤limit≤100, offset≥0), `ListFilter` (frozen dataclass, all fields optional, default sort_by="report_date", sort_dir="desc"). Full type hints and docstrings on every class.

---

## Layer 3: Domain — entities

- [ ] 3. Implement `domain/entities.py`: `AuditEventSummary` (frozen dataclass — event_id, event_type, actor_id?, actor_ip?, incident_id?, created_at, payload: dict). Full type hints and docstring.

- [ ] 4. Implement `IncidentSummary` (frozen dataclass — 11 fields for list view). Full type hints and docstring.

- [ ] 5. Implement `IncidentDetail` (frozen dataclass — all Section A–J fields + notes: list[str] + audit_timeline: list[AuditEventSummary]). Full type hints and docstring.

- [ ] 6. Implement `AdminNote` (frozen dataclass — 5 optional fields: text, status, risk_level, supervisory_authority_notified, supervisory_notification_date). Full type hints and docstring.

---

## Layer 4: Domain — events and exceptions

- [ ] 7. Implement `domain/events.py`: `IncidentStatusChanged`, `IncidentNoteAdded` (both frozen dataclasses). Docstrings.

- [ ] 8. Implement `domain/exceptions.py`: `IncidentNotFound`, `InvalidStatusTransition`, `NoteTextTooLong`, `SupervisoryDateRequired`, `SupervisoryDateInFuture` — all `Exception` subclasses with docstrings.

---

## Layer 5: Application ports

- [ ] 9. Implement `application/ports/driving.py`: `ListIncidents`, `ShowIncident`, `UpdateIncident`, `ShowAuditTimeline` — all `Protocol`. Full type-annotated signatures. Docstrings on class and `__call__`.

- [ ] 10. Implement `application/ports/driven.py`: `IncidentReader`, `IncidentMutator`, `AuditEventReader`, `AdminAuthDependency` — all `Protocol`. Full type-annotated signatures. Docstrings. `AuditLog` is the kernel type — import it from `naruszenia.kernel.shared_kernel.audit` (do not redefine it).

---

## Layer 6: Use cases

- [ ] 11. Implement `use_cases/list_incidents.py`: `make_list_incidents(reader: IncidentReader) -> ListIncidents`. Factory returns an async callable delegating to `reader.list`. Docstring on factory and inner function.

- [ ] 12. Implement `use_cases/show_incident.py`: `make_show_incident(reader, audit_reader) -> ShowIncident`. Fetches detail, raises `IncidentNotFound` if None. Merges `audit_timeline` from `audit_reader.list_for_incident`. Docstrings.

- [ ] 13. Implement `use_cases/update_incident.py`: `make_update_incident(reader, mutator, audit_log) -> UpdateIncident`. Validates `AdminNote`: (a) note text ≤ 2000 chars or raises `NoteTextTooLong`; (b) `supervisory_authority_notified=True` requires `supervisory_notification_date` or raises `SupervisoryDateRequired`; (c) `supervisory_notification_date` ≤ today or raises `SupervisoryDateInFuture`. Calls mutator method(s), appends audit event. Returns refreshed detail. Docstrings.

- [ ] 14. Implement `use_cases/show_audit.py`: `make_show_audit(reader, audit_reader) -> ShowAuditTimeline`. Verifies incident exists, delegates to `audit_reader`. Docstrings.

---

## Layer 7: Driven SQLAlchemy adapters

- [ ] 15. Implement `adapters/driven/sqlalchemy_incident_reader.py`: `SqlalchemyIncidentReader` — `@dataclass(frozen=True)` holding `session: AsyncSession`. Implements `IncidentReader`. `list` method: builds SELECT from `incident_table` with optional WHERE clauses for each filter field, ORDER BY, LIMIT/OFFSET, and a COUNT(*) subquery for total. `get_by_public_id` method: SELECT WHERE public_id = :pid. Maps rows to `IncidentSummary` / `IncidentDetail`. Docstrings on class and each method.

- [ ] 16. Implement `adapters/driven/sqlalchemy_incident_mutator.py`: `SqlalchemyIncidentMutator` — `@dataclass(frozen=True)`. Implements `IncidentMutator`. Three methods: `update_status`, `update_risk_level`, `update_supervisory_fields` — each is an async `UPDATE` using SQLAlchemy Core (not ORM). Docstrings.

- [ ] 17. Implement `adapters/driven/sqlalchemy_audit_event_reader.py`: `SqlalchemyAuditEventReader` — `@dataclass(frozen=True)`. Implements `AuditEventReader`. `list_for_incident` queries `audit_event` table WHERE `incident_id = :id` ORDER BY `created_at ASC`. Maps rows to `AuditEventSummary`. Docstring.

- [ ] 18. Create `adapters/driven/models.py`: imports `incident_table` from kernel persistence metadata (not from incident-intake slice). Expose it as a re-export so this adapter module has a stable local reference. Docstring at module level.

---

## Layer 8: Driving HTTP adapter

- [ ] 19. Implement Pydantic schemas in `adapters/driving/http_admin_review.py`: `IncidentSummarySchema`, `AuditEventSchema`, `IncidentDetailSchema`, `IncidentListResponse`, `AuditTimelineResponse`, `PatchIncidentRequest` — all `BaseModel` with `extra="forbid"`. Full field annotations. Docstrings.

- [ ] 20. Implement `require_admin` FastAPI dependency function in the same file: extracts Bearer token from `Authorization` header, calls `decode_access` from kernel security, returns `AdminId`. Raises `HTTPException(401)` on any `jwt.PyJWTError`. Docstring.

- [ ] 21. Implement `GET /api/incidents` route: accepts query params for all `ListFilter` fields and `Pagination`; calls `ListIncidents` use case; returns `IncidentListResponse`. Map `IncidentNotFound` → 404, validation errors → 422. Docstring on route handler.

- [ ] 22. Implement `GET /api/incidents/{public_id}` route: calls `ShowIncident`; returns `IncidentDetailSchema`. Map `IncidentNotFound` → 404. Docstring.

- [ ] 23. Implement `PATCH /api/incidents/{public_id}` route: parses `PatchIncidentRequest`; constructs `AdminNote`; extracts actor IP from `Request`; calls `UpdateIncident`; returns `IncidentDetailSchema`. Map domain exceptions to HTTP codes (see design.md OWASP table). Docstring.

- [ ] 24. Implement `GET /api/incidents/{public_id}/audit` route: calls `ShowAuditTimeline`; returns `AuditTimelineResponse`. Map `IncidentNotFound` → 404. Docstring. Verify no PUT/PATCH/DELETE routes exist for audit resources (architecture test will catch if added).

---

## Layer 9: Alembic migration

- [ ] 25. Generate Alembic migration `add_admin_review_composite_index`: `op.create_index("idx_incident_status_report_date", "incident", ["status", "report_date"])`. Verify autogenerate detects the new index. Add downgrade: `op.drop_index(...)`. Run `uv run alembic upgrade head` against a local dev database to confirm it applies cleanly.

---

## Layer 10: Unit tests

- [ ] 26. Write `tests/unit/slices/admin_review/test_domain_entities.py`: test `Pagination` raises `ValueError` on limit > 100; test `Pagination` raises on offset < 0; test `IncidentStatus` enum values; test `AdminNote` construction.

- [ ] 27. Write `tests/unit/slices/admin_review/test_list_incidents_use_case.py`: use `FakeIncidentReader` (in-memory list); assert `make_list_incidents` delegates filter and pagination correctly; assert returned tuple matches fake data.

- [ ] 28. Write `tests/unit/slices/admin_review/test_show_incident_use_case.py`: assert `make_show_incident` raises `IncidentNotFound` when reader returns None; assert detail is returned when reader has data.

- [ ] 29. Write `tests/unit/slices/admin_review/test_update_incident_use_case.py`:
  - Assert `NoteTextTooLong` raised when `text` is 2001 chars.
  - Assert `SupervisoryDateRequired` raised when `supervisory_authority_notified=True` and `supervisory_notification_date=None`.
  - Assert `SupervisoryDateInFuture` raised when `supervisory_notification_date` is tomorrow.
  - Assert `IncidentNotFound` raised when reader returns None.
  - Assert `FakeAuditLog.append` called exactly once on successful mutation.

- [ ] 30. Write `tests/unit/slices/admin_review/test_show_audit_use_case.py`: assert `IncidentNotFound` raised when incident does not exist; assert timeline returned sorted oldest-first.

---

## Layer 11: Integration tests (real PostgreSQL)

- [ ] 31. Write `tests/integration/slices/admin_review/test_sqlalchemy_incident_reader.py`: create fixture incidents in test database; assert `list` returns correct count with status filter; assert `get_by_public_id` returns None for missing; assert partial reporter_email match works via ILIKE.

- [ ] 32. Write `tests/integration/slices/admin_review/test_sqlalchemy_incident_mutator.py`: assert `update_status` persists new value; assert `update_risk_level` persists; assert `update_supervisory_fields` persists both boolean and date.

- [ ] 33. Write `tests/integration/slices/admin_review/test_sqlalchemy_audit_event_reader.py`: insert 3 audit_events in non-sequential time order; assert `list_for_incident` returns them sorted ascending by `created_at`.

---

## Layer 12: BDD translation

- [ ] 34. Translate all 21 Gherkin scenarios from `specs/admin-review.md` verbatim into `backend/tests/bdd/features/admin_review.feature` using standard `.feature` file syntax. Each scenario must carry its `@PRD-###` and `@backend` tags.

- [ ] 35. Generate step-definition stubs in `backend/tests/bdd/steps/admin_review_steps.py` for every `Given`, `When`, `Then` step. Async steps wrap `asyncio.run(...)`. Mark the file with `@pytest.mark.bdd`. Implement steps using `TestClient` against a wired `FastAPI` app with fakes substituted for SQLAlchemy adapters.

---

## Layer 13: Acceptance test

- [ ] 36. Write `backend/tests/acceptance/test_admin_review_acceptance.py`: module docstring `Covers: PRD-008, PRD-009, PRD-010, PRD-011, PRD-012, PRD-020, PRD-023, PRD-033`. Cover at minimum: list-filter happy path, detail happy path, status-PATCH happy path, note-PATCH happy path, supervisory-date missing → 422, audit timeline read-only check. Use `@pytest.mark.acceptance`.

---

## Layer 14: Precommit verify

- [ ] 37. Run `uv run ruff check src/naruszenia/slices/admin_review/ && uv run ruff format src/naruszenia/slices/admin_review/` — fix any lint or format issues.

- [ ] 38. Run `uv run mypy --strict src/naruszenia/slices/admin_review/` — resolve all type errors. Pay attention to `Protocol` runtime-checkable decorators if used.

- [ ] 39. Run `uv run pytest -m architecture` — verify import-linter finds no cross-slice imports; verify inheritance AST test passes (no `abc.ABC`, no `Base*` subclass in admin_review).

- [ ] 40. Run `uv run pytest tests/unit/slices/admin_review/ tests/bdd/ -m bdd tests/acceptance/test_admin_review_acceptance.py` — all tests must pass (integration tests require PostgreSQL, run separately or skip with `-m "not integration"`).
