---
change: end-to-end-tracer
status: proposed
covers: [PRD-021]
author: backend-developer
date: 2026-05-11
research:
  - docs/research/architektura-szkic.md "Demo scenariusze" (the canonical happy-path flow)
  - docs/research/benchmarks.md "Nisza projektu" (export + audit as the differentiator)
  - docs/parallelism-plan.md Wave 5 — `end-to-end-tracer` is the final gate after every slice + composition lands
---

# Proposal: end-to-end-tracer

## Why (rationale)

Each slice ships with its own BDD layer that exercises its endpoints in isolation against
fake adapters. The composition root has its own thin smoke test (`test_app_composition_*`)
that verifies routers are mounted and security middleware is applied. Neither layer
exercises a full *cross-slice* happy path against the assembled monolith.

`docs/parallelism-plan.md` Wave 5 explicitly names this gap: after `app-composition`
lands, an `end-to-end-tracer` must verify that the same single FastAPI process serving
every slice can carry one incident through its entire lifecycle without any test doubles
on the application boundary. That is the contract the diploma demo (`architektura-szkic.md
"Demo scenariusze"`) requires: open browser → submit → admin login → review → export.

This change adds a single long BDD scenario plus a complementary pytest-acceptance test
that drive the composed app through every endpoint in production-realistic order:

1. **Public intake** — anonymous POST `/api/incidents` with a complete form payload.
2. **Admin login** — POST `/api/auth/login` returning a JWT.
3. **Admin list** — GET `/api/incidents` with the JWT.
4. **Status change** — PATCH `/api/incidents/{public_id}` to `IN_REVIEW`.
5. **Attachment upload** — POST a 1 KB PDF to `/api/incidents/{public_id}/attachments`.
6. **CSV export** — GET `/api/incidents/export.csv`.
7. **PDF export** — GET `/api/incidents/{public_id}/export-uodo-draft.pdf`
   (conditionally skipped on hosts without `pango`/`cairo` — the slice already
   integration-tests its own renderer).
8. **Audit trail** — GET `/api/audit-events` and assert every action above produced
   the expected event type.

The single shared session must thread through all eight steps using the same JWT and the
same `public_id` — that's the property neither per-slice BDDs nor the composition smoke
test guarantees.

## What

### Test artefacts (no production code)

This change ships test code only. The composed app under `naruszenia.app.main` is the
artefact being tested; no production module is modified.

- `backend/tests/acceptance/test_end_to_end_tracer_acceptance.py`
  - Marker: `@pytest.mark.acceptance` + custom `@pytest.mark.e2e`
  - Uses `httpx.AsyncClient` against `create_app(settings)` with a real Postgres
    database (resolved via the existing test conftest fixtures).
  - One test function: `test_full_lifecycle_happy_path`. Linear, ~120 LOC.

- `backend/tests/bdd/features/e2e-tracer.feature`
  - One scenario, eight `When`/`Then` blocks plus a `Given` setup block.
  - Tags: `@e2e @backend @PRD-021`.

- `backend/tests/bdd/test_e2e_tracer_bdd.py`
  - Step bindings for the feature; reuses an admin-account fixture from the auth
    slice's BDD steps (or seeds a new one inline).

- `backend/tests/bdd/steps/e2e_tracer_steps.py` (if separate steps file is preferred)
  - Step definitions shared with the acceptance test where the same HTTP client is
    handy.

### Pytest marker registration

- Add `e2e` to `[tool.pytest.ini_options].markers` in `pyproject.toml`. Marker selection:
  `uv run pytest -m e2e` runs only the tracer; the tracer is excluded from `-m "not slow"`
  selections because it touches the real DB and is slower than typical acceptance tests.

### Configuration

- Conditional skip helper: a `_weasyprint_available()` function tries to import
  `weasyprint` and returns `False` if the system libs are missing. The PDF step is
  guarded by `pytest.skip(...)` inside the test body rather than via
  `pytest.importorskip` so the rest of the flow always runs.

## In scope

- Driving the composed FastAPI app through every endpoint that has shipped in Waves 1–5.
- Cross-slice audit-trail verification: one `GET /api/audit-events` request must return
  events emitted by intake, auth, admin-review, attachments, and export.
- A single shared `public_id` and JWT used by every step after the corresponding action.
- A pytest-bdd feature mirroring the acceptance test for traceability and demo replay.

## Out of scope

- **Frontend e2e (Playwright)** — Waves 4 (frontend-public-form, frontend-admin-panel)
  have not landed yet. Once they do, a sibling `frontend-e2e-tracer` change can layer
  Playwright on top of the backend tracer. This change does not add Playwright config
  or fixtures.
- **Negative-path coverage** — per-slice BDDs already cover 401/403/404/422/429 paths.
  The tracer is the *happy-path smoke* across slices; it does not duplicate failure
  cases.
- **Performance / load testing** — the tracer asserts correctness, not latency. SLO
  testing is deferred to a separate observability change.
- **New PRDs** — the tracer covers PRD-021 (the composition contract) and indirectly
  exercises PRD-001/007/008/009/013/014/015. No new PRD is needed; the
  `prd-keeper` agent confirms PRD-021 already mentions a composed flow.

## PRDs covered

- **PRD-021** — App composition: routers mounted, middleware applied, end-to-end flow
  works. The tracer is the executable proof.

Secondary verification (already covered by slice acceptance tests; the tracer just
re-exercises in a shared context): PRD-001, PRD-007, PRD-008, PRD-009, PRD-013, PRD-014,
PRD-015.

## Dependencies on other slices and changes

- All slices must be implemented and wired into `app/composition.py` before this change
  can land. The dependency graph (Wave 1 → 5) is enforced by ordering, not import.
- `slice-export` must be archived first — the tracer's step 6 (CSV) and step 7 (PDF)
  depend on the export router being mounted.

## Dependency additions

None. The tracer uses libraries already in `backend/pyproject.toml`:

- `httpx` (already a transitive of `fastapi` testclient or directly listed).
- `pytest-bdd` (already used for slice BDDs).
- WeasyPrint is *checked* but never *required*: the PDF step gracefully skips when
  system libs are absent.
