---
change: end-to-end-tracer
covers: [PRD-021]
---

# Tasks: end-to-end-tracer

The tracer is a test-only change. No new production module is created. All work lands
under `backend/tests/`.

---

## Group 0 — Pytest marker registration

- [ ] Add `e2e: end-to-end smoke flow spanning every slice via the composed app` to
      `[tool.pytest.ini_options].markers` in `backend/pyproject.toml`.
- [ ] Confirm `uv run pytest --markers` lists the new `e2e` marker.

---

## Group 1 — Shared helpers

- [ ] Add a `_weasyprint_available()` helper inside the acceptance test module (NOT a
      shared fixture — the function is tiny and used only here):
      ```python
      def _weasyprint_available() -> bool:
          try:
              import weasyprint  # noqa: F401
          except (ImportError, OSError):
              return False
          return True
      ```
- [ ] Build a complete `IncidentCreateRequest`-shaped payload constant
      `INCIDENT_PAYLOAD` that satisfies validation. Reuse the payload already used in
      `tests/acceptance/test_incident_intake_acceptance.py` if available — copy it
      locally rather than importing from another test module.
- [ ] If a shared admin-seeding helper already exists under `tests/conftest.py` or
      `tests/acceptance/conftest.py`, reuse it. Otherwise add a local async fixture
      `seeded_admin` that inserts one row into `user_account` using the kernel's
      `password_hasher.hash(...)`.

---

## Group 2 — Acceptance test

- [ ] Create `backend/tests/acceptance/test_end_to_end_tracer_acceptance.py`.
      Module docstring: `Covers: PRD-021.`
      Markers: `pytestmark = [pytest.mark.acceptance, pytest.mark.e2e]`.
      One test function `test_full_lifecycle_happy_path(client, seeded_admin)`:
      1. POST `/api/incidents` with `INCIDENT_PAYLOAD` (no auth header). Assert 201,
         capture `public_id`.
      2. POST `/api/auth/login` with `seeded_admin` credentials. Assert 200, capture
         `access_token`. Build a single `auth_headers = {"Authorization": f"Bearer
         {access_token}"}` dict reused below.
      3. GET `/api/incidents` with `auth_headers`. Assert 200 and that `public_id`
         appears in `body["items"]`.
      4. PATCH `/api/incidents/{public_id}` with `auth_headers` and body
         `{"status": "IN_REVIEW"}`. Assert 200 and `body["status"] == "IN_REVIEW"`.
      5. POST `/api/incidents/{public_id}/attachments` with `auth_headers` and a 1024-byte
         PDF payload (use `b"%PDF-1.4\n" + b"0" * 1015` for magic bytes + size). Assert
         201, capture `attachment_id`.
      6. GET `/api/incidents/export.csv` with `auth_headers`. Assert 200, header
         `Content-Type` starts with `text/csv`, and `public_id` is a substring of the
         body.
      7. If `_weasyprint_available()`: GET
         `/api/incidents/{public_id}/export-uodo-draft.pdf` with `auth_headers`; assert
         200, header `Content-Type == "application/pdf"`, body starts with `b"%PDF"`.
         Otherwise call `pytest.skip("WeasyPrint system libs missing")` *for the PDF
         leg only* — wrap in a try/except `pytest.skip.Exception` so the remaining
         step still runs.
      8. GET `/api/audit-events` with `auth_headers`. Collect event types from
         `body["items"][*]["event_type"]`. Assert that the set contains at minimum:
         `INCIDENT_CREATED`, `ADMIN_LOGIN`, `STATUS_CHANGED`, `ATTACHMENT_UPLOADED`,
         `EXPORT_CSV`. When the PDF leg ran, also assert `EXPORT_PDF`.

- [ ] Ensure the test uses a fresh database (Postgres conftest fixtures already provide
      transactional rollback). If a `db_clean` or `database_url` fixture is required,
      reuse the one used by `test_incident_intake_acceptance.py`.

---

## Group 3 — BDD feature file

- [ ] Create `backend/tests/bdd/features/e2e-tracer.feature` with the single scenario
      from `specs/e2e-tracer.md` verbatim.
- [ ] Create `backend/tests/bdd/test_e2e_tracer_bdd.py`:
      `pytestmark = [pytest.mark.bdd, pytest.mark.e2e]`.
      `scenarios("features/e2e-tracer.feature")`.
- [ ] Implement step bindings (use `target_fixture` to thread `public_id`, `access_token`,
      `auth_headers`, and `last_response` between steps). Reuse `_weasyprint_available()`
      for the conditional `Given` step — bind it to call `pytest.skip(...)` when the
      libs are missing.

---

## Group 4 — PRD-traceability check

- [ ] Run `uv run python scripts/check_acceptance_coverage.py` and confirm PRD-021 is
      now also covered by `test_end_to_end_tracer_acceptance.py` in addition to the
      existing `test_app_composition_acceptance.py`. No orphans, no dangling refs.

---

## Group 5 — Architecture and lint gates

- [ ] Run `uv run pytest -m architecture` — must pass (this change adds no new imports
      under `src/`, so contracts should remain green).
- [ ] Run `uv run lint-imports` — must pass.
- [ ] Run `uv run ruff check tests/acceptance/test_end_to_end_tracer_acceptance.py
      tests/bdd/test_e2e_tracer_bdd.py` — zero errors.
- [ ] Run `uv run mypy --strict tests/acceptance/test_end_to_end_tracer_acceptance.py`
      — zero errors. (Tests under `tests/bdd/` are not in the mypy --strict path; ruff
      coverage is sufficient.)

---

## Group 6 — Smoke verification

- [ ] Run `uv run pytest -m e2e -v` — both the acceptance test and the BDD scenario
      execute against the composed app. On a host without `pango`/`cairo` the PDF step
      is skipped; on CI with libs installed it runs fully.
- [ ] Run `uv run pytest -m "acceptance and not slow"` — the existing suite plus the
      new tracer all stay green.
- [ ] Run `uv run pytest -m bdd` — the existing BDD set plus `e2e-tracer.feature` all
      stay green.

---

## Definition of Done

This change is complete when ALL of the following are true:

1. All tasks above are checked.
2. `uv run pytest -m e2e` passes (with or without WeasyPrint system libs).
3. `uv run pytest -m "acceptance and not slow"` passes.
4. `uv run pytest -m bdd -k tracer` passes.
5. `uv run pytest -m architecture` passes.
6. `uv run lint-imports` passes (5 contracts kept).
7. `uv run python scripts/check_acceptance_coverage.py` reports PRD-021 covered by
   both `test_app_composition_acceptance.py` and `test_end_to_end_tracer_acceptance.py`.
