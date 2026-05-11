---
change: slice-export
covers: [PRD-014, PRD-015]
---

# Tasks: slice-export

Checkboxes consumed by `slice-builder`. Groups marked "(parallel-safe)" may run concurrently
with peers at the same level. Wiring + composition root are out of scope for `slice-builder`
— Group 9 is a manual main-thread task after the agent returns.

---

## Group 0 — Dependency lock (Context7 MCP)

- [x] Run `/add-dep weasyprint --backend`. Confirm Context7 returns the **64.x** line as
      current stable; record version in the slice's design log if it differs. Update
      `backend/pyproject.toml` + `uv.lock`.
- [x] Verify `jinja2` is present in `pyproject.toml`. If not (it is a Starlette transitive
      dep but not always explicit), run `/add-dep jinja2 --backend`.
- [x] Document the system-lib requirement in `docs/architecture.md` ("Dev setup" section):
      macOS → `brew install pango cairo libffi`; Linux/Docker → `apt-get install
      libpango-1.0-0 libpangoft2-1.0-0 libcairo2`. Add a one-line bullet under the existing
      stack list — do NOT add a new section.

---

## Group 1 — Domain layer (no I/O; pure Python)

- [x] Create `backend/src/naruszenia/slices/export/` directory tree:
      `domain/`, `application/ports/`, `application/use_cases/`,
      `adapters/driving/`, `adapters/driven/templates/`, and `__init__.py` files at every level.
- [x] Implement `domain/value_objects.py`:
      `IncidentSnapshot`, `IncidentExportRow`, `UodoDraftSections`, `UodoDraftDocument`
      — all frozen dataclasses with full type annotations + docstrings. No third-party
      imports. No enum imports from `incident_intake` — represent enum values as `str`.
- [x] Implement `domain/events.py`:
      `CsvRegisterExported`, `UodoDraftExported` (frozen dataclasses inheriting from
      `DomainEvent` from `kernel.shared_kernel.events`). Fields per design.md.
- [x] Implement `domain/exceptions.py`:
      `IncidentNotFound` (subclass `Exception`, one-line docstring).
- [x] Implement `domain/csv_projection.py`:
      `HEADER_ROW: str` constant (PRD-014 column order, comma-joined, no trailing newline).
      `row_from_snapshot(snapshot: IncidentSnapshot) -> IncidentExportRow` — pure mapping,
      handles `"[anonymous]"` substitution when `report_type == "ANONYMOUS"` or
      `reporter_email is None`. Semicolon-joins multi-valued `breach_type`.
- [x] Implement `domain/uodo_projection.py`:
      `build_sections(snapshot, controller_name) -> UodoDraftSections` — pure mapping of
      `IncidentSnapshot` fields into the five UODO ZSI sections per design.md. Labels are
      Polish strings; empty / `None` values render as `"—"`.
- [x] Write domain unit tests in `backend/tests/slices/export/domain/`:
      - `test_csv_projection.py`: anonymous report → `"[anonymous]"`; identified report →
        actual email; multi-value `breach_type` → semicolon-joined; missing
        `affected_persons_count` → empty string; boolean fields → `"true"` / `"false"`.
      - `test_uodo_projection.py`: every section produces the expected `(label, value)`
        pairs; `None` values render as `"—"`; multi-valued enums join with `", "`.

---

## Group 2 — Application ports (no I/O; Protocol definitions)

- [x] Implement `application/ports/driving.py`:
      `ExportRegisterCsv` (returns `AsyncIterator[bytes]`), `ExportUodoDraftPdf`
      (returns `bytes`). Both as `typing.Protocol`. Single `__call__` each. Docstrings
      describe pre/post conditions.
- [x] Implement `application/ports/driven.py`:
      `IncidentReader`, `IncidentLister`, `PdfRenderer`, `AuditLog`, `Clock` as
      `typing.Protocol`. `AuditLog.append` accepts `AuditEntry` from kernel.
      `Clock.now()` returns `Timestamp`. Each method fully type-annotated.
- [x] Write Protocol-shape unit tests in `backend/tests/slices/export/application/`:
      Verify that simple fakes satisfy each Protocol via attribute presence + signature
      (use `typing.get_type_hints` to confirm method signatures match).

---

## Group 3 — Use cases (parallel-safe with Group 4)

- [x] Implement `application/use_cases/export_register_csv.py`:
      Factory `make_export_register_csv(*, incidents, audit_log, clock) -> ExportRegisterCsv`.
      Returns an async generator that:
        (1) yields `HEADER_ROW + "\n"` as bytes;
        (2) iterates `incidents.list_all()`, maps via `row_from_snapshot`, serialises
            via `csv.writer` to a `StringIO`, yields the encoded line;
        (3) after the loop, calls `audit_log.append(EXPORT_CSV entry)` with the final
            `row_count` and `generated_at = clock.now()`.
      Full docstring. `mypy --strict` compliant.
- [x] Implement `application/use_cases/export_uodo_draft_pdf.py`:
      Factory `make_export_uodo_draft_pdf(*, incidents, renderer, audit_log, clock, app_name, controller_name) -> ExportUodoDraftPdf`.
      Logic per design.md: read → raise `IncidentNotFound` on `None`; build sections;
      render PDF; append audit event; return bytes.
- [x] Write application unit tests with fake adapters in
      `backend/tests/slices/export/application/`:
      - `test_export_register_csv.py`: empty register (only header row + audit event);
        3-row register (header + 3 lines + audit event with `row_count=3`); anonymous-row
        masking; clock-frozen timestamp in audit payload.
      - `test_export_uodo_draft_pdf.py`: happy path returns bytes from fake renderer,
        audit event recorded; unknown public_id raises `IncidentNotFound`; sections
        carry the correct labels.

---

## Group 4 — Driven adapters (parallel-safe with Group 3)

- [x] Implement `adapters/driven/templates/uodo_draft.html.j2`:
      Single-file Jinja2 template. Embedded `<style>` block: `@page { size: A4; margin: 2cm; }`,
      `body { font-family: sans-serif; font-size: 11pt; }`, `h1 { font-size: 18pt; }`,
      label-value tables. Renders `document.public_id`, `document.app_name`, the five
      sections as labelled tables, and a footer with `document.generated_at` in ISO-8601
      UTC. No external assets, no `<img>`, no `@font-face`.
- [x] Implement `adapters/driven/weasyprint_pdf_renderer.py`:
      `WeasyprintPdfRenderer` frozen dataclass holding `template_env: jinja2.Environment`.
      `render(document)` renders the template, then offloads `weasyprint.HTML(string=html).write_pdf()`
      to a thread via `asyncio.to_thread` (WeasyPrint is sync). Module-level helper
      `make_template_environment() -> jinja2.Environment` configured with
      `FileSystemLoader` pointing at the slice's `templates/` directory,
      `autoescape=jinja2.select_autoescape(["html", "j2"])`. Full docstrings.
- [x] Write adapter integration tests in
      `backend/tests/slices/export/adapters/`:
      - `test_weasyprint_pdf_renderer.py` (`@pytest.mark.integration`): render a fixed
        `UodoDraftDocument`; assert the result is non-empty bytes; assert the bytes start
        with `b"%PDF"` magic header; do NOT pixel-compare (rendering is non-deterministic).

---

## Group 5 — Driving adapter: HTTP router

- [x] Implement `adapters/driving/http_export.py`:
      `ExportConfig` frozen dataclass (empty for v1, kept for future).
      `ExportDependencies` frozen dataclass with `export_register_csv`,
      `export_uodo_draft_pdf`, `require_admin`.
      Factory `build_export_router(*, deps: ExportDependencies, config: ExportConfig) -> APIRouter`.
      Two route functions:
      - `GET /api/incidents/export.csv`:
        Returns `StreamingResponse(generator, media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=\"incident-register-<UTC-date>.csv\""})`.
      - `GET /api/incidents/{public_id}/export-uodo-draft.pdf`:
        Returns `Response(content=pdf_bytes, media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=\"uodo-draft-<public_id>.pdf\""})`.
        Catches `IncidentNotFound` → 404 with `{"detail": "Incident not found"}`.
      Both endpoints depend on `Depends(require_admin)` for JWT validation. No Pydantic
      response model (responses are bytes).

---

## Group 6 — Alembic migration

- [x] **NONE needed.** The export slice does not introduce new tables — it reads from
      `incident` (owned by `slice-incident-intake`) and writes to `audit_event` (owned by
      `kernel.observability`). Confirm by running `uv run alembic check` after the slice
      lands and observing zero pending migrations.

---

## Group 7 — Acceptance test

- [x] Create `backend/tests/acceptance/test_export_acceptance.py`.
      Module docstring: `Covers: PRD-014, PRD-015.`
      Marker: `@pytest.mark.acceptance`.
      Uses fakes for all driven adapters (FakeIncidentLister, FakeIncidentReader,
      FakePdfRenderer, FakeAuditLog, FrozenClock). No real DB or WeasyPrint required for
      acceptance layer.
      Minimum coverage:
      - `test_export_csv_happy_path` — 200, `Content-Type: text/csv`, header row matches
        spec, audit event `EXPORT_CSV` written with correct row_count.
      - `test_export_csv_anonymises_anonymous_email` — anonymous report row contains
        `"[anonymous]"` in the email column.
      - `test_export_csv_requires_admin` — 401 without JWT.
      - `test_export_csv_empty_register` — 200 with header row only, audit event row_count=0.
      - `test_export_uodo_pdf_happy_path` — 200, `Content-Type: application/pdf`,
        body equals the fake renderer's output, audit event `EXPORT_UODO_DRAFT` written.
      - `test_export_uodo_pdf_unknown_incident` — 404.
      - `test_export_uodo_pdf_requires_admin` — 401 without JWT.

---

## Group 8 — BDD feature file (run after Group 5)

- [x] Run `/bdd-from-spec slice-export` to translate
      `openspec/changes/slice-export/specs/export.md` into
      `backend/tests/bdd/features/export.feature` and generate step-definition stubs
      under `backend/tests/bdd/steps/export_steps.py`.
- [x] Complete all step definitions so that `uv run pytest -m bdd -k export` passes.
      Every scenario tagged `@PRD-014` or `@PRD-015` must have a passing step
      definition before this change can be archived.

---

## Group 9 — Composition root wiring (NOT for slice-builder; manual main-thread)

- [ ] Add `backend/src/naruszenia/app/wiring/export.py` modelled after
      `wiring/attachments.py`:
      - Local `SessionIncidentReader` (queries `incident_table`) implementing
        `IncidentReader`.
      - Local `SessionIncidentLister` (uses SQLAlchemy `stream_results=True` +
        `yield_per(100)`) implementing `IncidentLister`.
      - `wire_export(app, ctx) -> None` that builds use cases per request via
        `ctx.session_factory()`, attaches a `BackgroundTask` to the CSV `StreamingResponse`
        so the audit-event session commit runs *after* the body is sent.
- [ ] Update `backend/src/naruszenia/app/wiring/__init__.py` to re-export `wire_export`.
- [ ] Update `backend/src/naruszenia/app/main.py` to call `wire_export(app, ctx)` AFTER
      every other slice (export reads what they produce).
- [ ] No changes to `composition.py`'s `AppContext` are required — exports use only
      the existing `session_factory`, `event_bus`, and `jwt_config` already in the context.

---

## Group 10 — Architecture and lint gates

- [x] Run `uv run pytest -m architecture` — must pass with zero violations.
      Specifically verify:
      - `slices/export` does NOT import from any other slice.
      - `slices/export` does NOT import from `naruszenia.app`.
      - Within `slices/export`: `adapters` only imports from `application`; `application`
        only imports from `domain`; `domain` imports nothing from the slice tree.
      - `weasyprint` and `jinja2` are imported only under `slices/export/adapters/driven/`.
- [x] Run `uv run lint-imports` — must pass.
- [x] Run `uv run mypy --strict src/naruszenia/slices/export/` — zero errors.
- [x] Run `uv run ruff check src/naruszenia/slices/export/ && uv run ruff format --check src/naruszenia/slices/export/` — zero errors.

---

## Definition of Done

This change is complete when ALL of the following are true:

1. All tasks above are checked (excluding Group 9, which is the manual wiring step
   tracked separately on the main thread).
2. `uv run pytest -m architecture` passes (zero violations).
3. `uv run pytest -m bdd -k export` passes (every `@PRD-014` / `@PRD-015` scenario green).
4. `uv run pytest -m acceptance -k export` passes.
5. `uv run pytest -m integration -k export` passes (WeasyPrint renders real PDF bytes).
6. `uv run python scripts/check_acceptance_coverage.py` reports PRD-014 + PRD-015 as
   covered; no orphans or dangling refs.
7. `uv run mypy --strict src/naruszenia/slices/export/` reports zero errors.
8. WeasyPrint version is pinned in `pyproject.toml` per Context7 lookup.
