---
side: backend
change: end-to-end-tracer
covers: [PRD-021]
---

# Capability spec — `end-to-end-tracer`

A single long BDD scenario that drives the composed FastAPI app through every endpoint
shipped in Waves 1–5. Translates 1:1 to
`backend/tests/bdd/features/e2e-tracer.feature`. Executable via `uv run pytest -m e2e`.

Tags: `@e2e @backend @PRD-021`.

---

## End-to-end happy path

### Scenario 01 — One incident lifecycle from public submission to UODO draft

```gherkin
@e2e @backend @PRD-021
Scenario: An incident travels from public submission to UODO draft in one composed session
  Given the composed FastAPI app is running against a clean database
  And one admin account exists with email "tracer-admin@example.org" and password "Tracer-Pass-1!"

  # ─── Step 1 ── Public intake ───────────────────────────────────────
  When an anonymous reporter submits a complete incident form via POST /api/incidents
  Then the response status code is 201
  And the response body has a "public_id" matching pattern "AHE-2026-\\d{3}"
  And one audit_event of type "INCIDENT_CREATED" is written

  # ─── Step 2 ── Admin login ─────────────────────────────────────────
  When the admin POSTs /api/auth/login with email "tracer-admin@example.org" and password "Tracer-Pass-1!"
  Then the response status code is 200
  And the response body has a non-empty "access_token"
  And one audit_event of type "ADMIN_LOGIN" is written

  # ─── Step 3 ── Admin list ──────────────────────────────────────────
  When the admin GETs /api/incidents with the access token
  Then the response status code is 200
  And the response body's "items" array contains an entry whose "public_id" equals the value captured in step 1

  # ─── Step 4 ── Status change ───────────────────────────────────────
  When the admin PATCHes /api/incidents/<public_id from step 1> with body {"status": "IN_REVIEW"}
  Then the response status code is 200
  And the response body has "status" equal to "IN_REVIEW"
  And one audit_event of type "STATUS_CHANGED" is written

  # ─── Step 5 ── Attachment upload ───────────────────────────────────
  When the admin uploads a 1024-byte PDF to POST /api/incidents/<public_id>/attachments
  Then the response status code is 201
  And the response body has a non-empty "id"
  And one audit_event of type "ATTACHMENT_UPLOADED" is written

  # ─── Step 6 ── CSV export ──────────────────────────────────────────
  When the admin GETs /api/incidents/export.csv with the access token
  Then the response status code is 200
  And the response header "Content-Type" starts with "text/csv"
  And the response body contains the public_id captured in step 1
  And one audit_event of type "EXPORT_CSV" is written

  # ─── Step 7 ── PDF export (conditional) ────────────────────────────
  Given WeasyPrint and its system libs are available on this host
  When the admin GETs /api/incidents/<public_id>/export-uodo-draft.pdf with the access token
  Then the response status code is 200
  And the response header "Content-Type" equals "application/pdf"
  And the first four bytes of the response body equal "%PDF"
  And one audit_event of type "EXPORT_PDF" is written

  # ─── Step 8 ── Audit trail ─────────────────────────────────────────
  When the admin GETs /api/audit-events with the access token
  Then the response status code is 200
  And the response body's "items" array contains at least one event of each of the following types:
    | event_type            |
    | INCIDENT_CREATED      |
    | ADMIN_LOGIN           |
    | STATUS_CHANGED        |
    | ATTACHMENT_UPLOADED   |
    | EXPORT_CSV            |
  And when step 7 was not skipped, the array additionally contains an event of type "EXPORT_PDF"
```

---

## Skip semantics

The `Given WeasyPrint and its system libs are available on this host` step is bound to
a function that calls `pytest.skip("WeasyPrint system libs missing")` when the libs are
absent. pytest-bdd treats the skip as a soft termination at that step boundary; the
preceding six steps and the final audit-trail step still execute. The audit-trail
assertion in step 8 omits `EXPORT_PDF` when the PDF leg was skipped.

## State threading

| State | Captured at | Used at |
|---|---|---|
| `public_id` | Step 1 response body | Steps 3, 4, 5, 6, 7, 8 |
| `access_token` / `auth_headers` | Step 2 response body | Steps 3, 4, 5, 6, 7, 8 |
| `attachment_id` | Step 5 response body | (not used; recorded for observability) |
| `event_types` | Step 8 response body | Final assertion set |

State is threaded via pytest-bdd `target_fixture` parameters on the binding functions.
