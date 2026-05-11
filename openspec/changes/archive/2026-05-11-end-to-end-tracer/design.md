---
change: end-to-end-tracer
status: proposed
covers: [PRD-021]
---

# Design: end-to-end-tracer

## Test artefact layout

```
backend/tests/
├── acceptance/
│   └── test_end_to_end_tracer_acceptance.py    # one test, linear flow
└── bdd/
    ├── features/
    │   └── e2e-tracer.feature                  # one scenario, 8 numbered steps
    └── test_e2e_tracer_bdd.py                  # scenarios() + step bindings
```

No new module under `backend/src/naruszenia/`. The composed app under
`naruszenia.app.main` is the artefact being tested.

---

## Flow under test

```
┌─────────────────────────────────────────────────────────────────────┐
│ 1. POST /api/incidents       (anonymous, no JWT)                    │
│    → 201, body.public_id                                            │
│    → audit_event INCIDENT_CREATED                                   │
│                                                                     │
│ 2. POST /api/auth/login      (seeded admin)                         │
│    → 200, body.access_token                                         │
│    → audit_event ADMIN_LOGIN                                        │
│                                                                     │
│ 3. GET /api/incidents        (JWT)                                  │
│    → 200, body.items[*].public_id contains the new id               │
│                                                                     │
│ 4. PATCH /api/incidents/{public_id}  (JWT, body {status: IN_REVIEW})│
│    → 200, body.status == "IN_REVIEW"                                │
│    → audit_event STATUS_CHANGED                                     │
│                                                                     │
│ 5. POST /api/incidents/{public_id}/attachments  (JWT, multipart)    │
│    → 201, body.id                                                   │
│    → audit_event ATTACHMENT_UPLOADED                                │
│                                                                     │
│ 6. GET /api/incidents/export.csv  (JWT)                             │
│    → 200, text/csv, body contains public_id                         │
│    → audit_event EXPORT_CSV                                         │
│                                                                     │
│ 7. GET /api/incidents/{public_id}/export-uodo-draft.pdf  (JWT)      │
│    → 200, application/pdf, body starts with b"%PDF"                 │
│    → audit_event EXPORT_PDF                                         │
│    [SKIPPED when WeasyPrint cannot load pango/cairo on this host]   │
│                                                                     │
│ 8. GET /api/audit-events  (JWT)                                     │
│    → 200, body contains the six event types above                   │
└─────────────────────────────────────────────────────────────────────┘
```

Every step uses the **same** `public_id` (captured at step 1) and the **same** JWT
(captured at step 2). Audit-trail assertions in step 8 are the integration property
the tracer adds on top of per-slice BDDs.

---

## Test fixtures

### `client` (function-scoped)

```python
@pytest_asyncio.fixture
async def client(settings: Settings) -> AsyncIterator[httpx.AsyncClient]:
    app = create_app(settings)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
        yield c
```

### `seeded_admin` (function-scoped)

Inserts one admin row into the `user` table with a known password. Reuses the auth
slice's user-creation helper from `tests/conftest.py` if present; otherwise inlines
a thin SQL insert against the kernel `password_hasher`.

```python
@pytest_asyncio.fixture
async def seeded_admin(session: AsyncSession) -> AdminCredentials:
    creds = AdminCredentials(email="tracer-admin@example.org", password="Tracer-Pass-1!")
    user_id = await _insert_admin(session, creds)
    await session.commit()
    return creds
```

### `incident_payload` (module-scoped)

A complete, validated payload for `POST /api/incidents` covering every required field
under `IncidentCreateRequest`. Lives next to the test to keep the file self-contained.

---

## Conditional WeasyPrint skip

```python
def _weasyprint_available() -> bool:
    """Return True iff WeasyPrint and its system libs load on this host."""
    try:
        import weasyprint  # noqa: F401
    except (ImportError, OSError):
        return False
    return True
```

The PDF step body starts with:

```python
if not _weasyprint_available():
    pytest.skip("WeasyPrint system libs (pango/cairo) not installed")
```

The skip is inside the test body rather than via `pytest.skipif(...)` decorator so the
preceding seven steps always run — only the PDF leg is conditionally skipped.

---

## BDD scenario (e2e-tracer.feature)

```gherkin
@e2e @backend @PRD-021
Scenario: An incident travels from public submission to UODO draft in one composed session
  Given the composed FastAPI app is running against a clean database
  And one admin account exists with email "tracer-admin@example.org" and password "Tracer-Pass-1!"

  # 1. Public intake
  When an anonymous reporter submits a complete incident form via POST /api/incidents
  Then the response status code is 201
  And the response body has a "public_id" matching pattern "AHE-2026-\\d{3}"

  # 2. Admin login
  When the admin POSTs /api/auth/login with the seeded credentials
  Then the response status code is 200
  And the response body has a non-empty "access_token"

  # 3. Admin list
  When the admin GETs /api/incidents with the access token
  Then the response status code is 200
  And the response body contains an incident whose public_id equals the one from step 1

  # 4. Status change
  When the admin PATCHes /api/incidents/{public_id} with body {"status": "IN_REVIEW"}
  Then the response status code is 200
  And the response body has "status" equal to "IN_REVIEW"

  # 5. Attachment upload
  When the admin uploads a 1024-byte PDF to POST /api/incidents/{public_id}/attachments
  Then the response status code is 201
  And the response body has a non-empty "id"

  # 6. CSV export
  When the admin GETs /api/incidents/export.csv
  Then the response status code is 200
  And the response header "Content-Type" starts with "text/csv"
  And the response body contains the public_id from step 1

  # 7. PDF export (conditional)
  Given WeasyPrint and its system libs are available on this host
  When the admin GETs /api/incidents/{public_id}/export-uodo-draft.pdf
  Then the response status code is 200
  And the response header "Content-Type" equals "application/pdf"
  And the first four bytes of the response body equal "%PDF"

  # 8. Audit trail
  When the admin GETs /api/audit-events
  Then the response status code is 200
  And the response body contains an event of type "INCIDENT_CREATED"
  And the response body contains an event of type "ADMIN_LOGIN"
  And the response body contains an event of type "STATUS_CHANGED"
  And the response body contains an event of type "ATTACHMENT_UPLOADED"
  And the response body contains an event of type "EXPORT_CSV"
```

The `Given WeasyPrint and its system libs are available on this host` step is bound
to a function that calls `pytest.skip(...)` when the libs are missing. pytest-bdd
treats the skip as a soft assertion, so the rest of the scenario remains visible in
reports.

---

## Architectural constraints (binding)

- No new production module. The tracer reads `naruszenia.app.main` and nothing else
  from the application code.
- Tests live under `backend/tests/` only — `[tool.ruff.lint.per-file-ignores]` already
  exempts that tree from `D` and `ANN`, so step-binding functions don't need full
  docstrings.
- Tests must not import from a single slice's internals — only via the public HTTP
  surface. This keeps the tracer immune to refactors inside any slice.
- No mocking of FastAPI middleware. The point of the tracer is to exercise the real
  composition root.

---

## Decision log

### Decision 1 — Real DB, not fakes

**Decision:** The tracer runs against a live Postgres instance via the existing
test conftest fixtures.

**Reason:** Per-slice acceptance tests already use fakes; what they cannot prove is
that the real SQLAlchemy session, audit middleware, and JWT validation cooperate
end-to-end. The tracer's value is precisely that integration property.

### Decision 2 — One scenario, eight steps

**Decision:** The BDD feature has exactly one scenario covering the full flow.

**Reason:** A scenario per step would lose the cross-step state property (same
`public_id`, same JWT). pytest-bdd's `target_fixture` lets us thread state between
steps cleanly. Multiple scenarios would either duplicate setup or invent shared
fixtures — both are more complex than one long scenario.

### Decision 3 — Conditional PDF skip, not test-suite skip

**Decision:** When `pango`/`cairo` are missing, only step 7 is skipped; steps 1–6 and
8 still run.

**Reason:** macOS dev hosts often lack the system libs. Skipping the whole tracer
would lose smoke coverage of intake + auth + admin-review + attachments + CSV export.
The PDF step is the single dependency on system libs; isolating the skip preserves
maximal coverage.

### Decision 4 — No Playwright in v1

**Decision:** No frontend e2e in this change.

**Reason:** Waves 4 (frontend features) have not landed. A Playwright tracer that
spins up the React SPA needs `frontend-public-form` and `frontend-admin-panel` first.
A sibling `frontend-e2e-tracer` change can add Playwright once they exist.

### Decision 5 — Acceptance test + BDD, not just one

**Decision:** Ship both `test_end_to_end_tracer_acceptance.py` and `e2e-tracer.feature`.

**Reason:** The acceptance test is the daily-driver smoke (fast `-m acceptance` selection);
the BDD feature documents the flow for the diploma demo and keeps step text reusable.
Both run the same composed app — duplication is intentional (acceptance for speed, BDD
for narrative).
