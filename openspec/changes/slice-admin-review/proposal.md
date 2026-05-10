# Proposal: slice-admin-review

## Why

GDPR Art. 33 ust. 5 (regulacje.md §4) mandates that every controller maintain an internal breach register documenting circumstances, impact, affected persons, remediation actions, the rationale for notifying (or not notifying) the supervisory authority, and any UODO reference number. This register must survive regulatory inspection. Without a structured admin review panel, the DPO has no tooling to fulfil this obligation: raw database rows are neither triageable nor auditable.

The `benchmarks.md` "RSA Archer / OneTrust 3-role model" confirms the industry standard: breaches flow through a triage workflow (Submitted → In Review → Escalated / Closed) with every state transition captured in an immutable audit trail. DFIR-IRIS (§6a) adds the evidence-chain timeline pattern. OneTrust IM (§5a) adds filter/sort/paginate on the case list. The absence of these capabilities is explicitly flagged in benchmarks.md as an anti-pattern: "Brak podglądu statusu po wysłaniu ... po wysłaniu cisza."

This slice implements the DPO-facing read + triage surface. It does not issue tokens (`auth` does that), does not write attachments (`slice-attachments` does that), and does not produce exports (`slice-export` does that). Its sole job is: let an authenticated admin read, search, triage, and annotate incidents, with every mutation captured in the kernel's AuditLog.

## PRDs Covered

- **PRD-008** — Admin lists all submissions with filters (status, severity, date range, reporter email) and pagination.
- **PRD-009** — Admin views full incident detail including all form fields and the immutable audit timeline.
- **PRD-010** — Admin changes incident status; every status change writes a `STATUS_CHANGED` audit event.
- **PRD-011** — Admin appends internal notes (max 2000 chars); each note writes a `NOTE_ADDED` audit event. Notes are never returned to reporters.
- **PRD-012** — ENISA risk score view: `risk_level` (already stored by intake) is exposed in the detail response; admin may update it via PATCH, which writes a `RISK_LEVEL_SET` audit event.
- **PRD-020** — Audit log is read-only: `GET /api/incidents/{public_id}/audit` is the only write-free view; no DELETE/PATCH/PUT exists on individual audit events.
- **PRD-023** — Internal breach register (Art. 33 ust. 5): the detail endpoint exposes all register-required fields — circumstances, impact, affected persons, remediation, UODO notification decision and reference.
- **PRD-033** — When `supervisory_authority_notified=TRUE` is set via PATCH, `supervisory_notification_date` MUST be present and ≤ today; otherwise HTTP 422.

## What

**4 HTTP endpoints:**

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/incidents` | Paginated list with filters |
| `GET` | `/api/incidents/{public_id}` | Full detail + nested audit timeline |
| `PATCH` | `/api/incidents/{public_id}` | Status change / note / risk_level / supervisory date |
| `GET` | `/api/incidents/{public_id}/audit` | Read-only audit timeline |

**4 use cases:** `make_list_incidents`, `make_show_incident`, `make_update_incident`, `make_show_audit`.

**Driven ports:**
- `IncidentReader` — queries the `incident` table for list and detail views.
- `IncidentMutator` — applies PATCH fields and writes within a transaction.
- `AuditEventReader` — queries `audit_event` for the timeline.
- `AuditLog` (kernel alias) — appended on every mutation.
- `AdminAuthDependency` — verifies the access JWT and returns `AdminId` via `decode_access`.

## In Scope

- List with filter by `status`, `severity` (risk_level), date range (`report_date`), and reporter email partial match.
- Sorting by `report_date` (default desc) and `status`.
- Offset-based pagination (limit max 100, default 20).
- Full detail response including all sections A–J + nested `notes` array + nested `audit_timeline`.
- PATCH fields: `status`, `internal_note` (text), `risk_level`, `supervisory_authority_notified`, `supervisory_notification_date`.
- ENISA risk-score view: `risk_level` from existing `incident.risk_level` column (no re-computation here; that is PRD-012's advisory endpoint, assigned to a future `risk-assessment` slice).
- Every PATCH writes one `audit_event` in the same database transaction.
- Read-only audit timeline endpoint.
- IP-anonymisation display: the read view shows `reporter_ip` as stored (anonymisation is done by `audit-log` scheduled job per PRD-016).
- Proposed new composite index on `(status, report_date)` for list filter performance.

## Out of Scope

- CSV/PDF export → `slice-export`.
- File upload and attachment retrieval → `slice-attachments`.
- Token issuance, refresh, logout → `auth`.
- Background scheduled jobs (IP anonymisation, retention) → `audit-log` / kernel.
- ENISA score re-computation endpoint → `risk-assessment` slice (future, PRD-012).
- Cross-slice domain events (no fan-out in this slice; `app/composition.py` handles wiring).

## PRD Gaps Identified

The following requirements are implied by the domain but lack a formal PRD entry. Flagged here for `prd-keeper` to file:

- **PRD-GAP-AR-01** — Admin can search incidents by reporter email partial match (the filter is mentioned in PRD-008's Gherkin but not as a discrete PRD requirement).
- **PRD-GAP-AR-02** — PATCH `risk_level` (admin overrides ENISA suggestion) writes a `RISK_LEVEL_SET` audit event. Mentioned in PRD-012's Gherkin but the owning slice is admin-review, not risk-assessment.
- **PRD-GAP-AR-03** — The list endpoint must return `total` count alongside `returned` and `offset` for correct frontend pagination controls. Implied by PRD-008 Gherkin but not stated as a formal requirement.
- **PRD-GAP-AR-04** — A note added via PATCH is never returned in any reporter-facing API response (isolation guarantee). PRD-011 states this but does not have a separate backend acceptance PRD distinct from the note creation one.

## PRD Citation Drift Note

`backend/tests/acceptance/test_incident_intake_acceptance.py` lists `PRD-013` in its `Covers:` docstring. PRD-013 covers admin attachment upload (slice-attachments), not incident intake. The intake slice covers PRD-001 through PRD-005, PRD-022, PRD-029 through PRD-032, and risk computation (PRD-012 partially). Recommendation: when `slice-attachments` lands, `prd-keeper` should remove `PRD-013` from the intake acceptance test `Covers:` line and add it to the attachments acceptance test.

## Affected Files

### New files under `backend/src/naruszenia/slices/admin_review/`

```
backend/src/naruszenia/slices/admin_review/__init__.py
backend/src/naruszenia/slices/admin_review/domain/__init__.py
backend/src/naruszenia/slices/admin_review/domain/entities.py
backend/src/naruszenia/slices/admin_review/domain/value_objects.py
backend/src/naruszenia/slices/admin_review/domain/events.py
backend/src/naruszenia/slices/admin_review/domain/exceptions.py
backend/src/naruszenia/slices/admin_review/application/__init__.py
backend/src/naruszenia/slices/admin_review/application/ports/__init__.py
backend/src/naruszenia/slices/admin_review/application/ports/driving.py
backend/src/naruszenia/slices/admin_review/application/ports/driven.py
backend/src/naruszenia/slices/admin_review/application/use_cases/__init__.py
backend/src/naruszenia/slices/admin_review/application/use_cases/list_incidents.py
backend/src/naruszenia/slices/admin_review/application/use_cases/show_incident.py
backend/src/naruszenia/slices/admin_review/application/use_cases/update_incident.py
backend/src/naruszenia/slices/admin_review/application/use_cases/show_audit.py
backend/src/naruszenia/slices/admin_review/adapters/__init__.py
backend/src/naruszenia/slices/admin_review/adapters/driving/__init__.py
backend/src/naruszenia/slices/admin_review/adapters/driving/http_admin_review.py
backend/src/naruszenia/slices/admin_review/adapters/driven/__init__.py
backend/src/naruszenia/slices/admin_review/adapters/driven/sqlalchemy_incident_reader.py
backend/src/naruszenia/slices/admin_review/adapters/driven/sqlalchemy_incident_mutator.py
backend/src/naruszenia/slices/admin_review/adapters/driven/sqlalchemy_audit_event_reader.py
backend/src/naruszenia/slices/admin_review/adapters/driven/models.py
```

### New Alembic migration

```
backend/alembic/versions/<timestamp>_add_admin_review_composite_index.py
```

### New test files under `backend/tests/`

```
backend/tests/unit/slices/admin_review/__init__.py
backend/tests/unit/slices/admin_review/test_domain_entities.py
backend/tests/unit/slices/admin_review/test_list_incidents_use_case.py
backend/tests/unit/slices/admin_review/test_show_incident_use_case.py
backend/tests/unit/slices/admin_review/test_update_incident_use_case.py
backend/tests/unit/slices/admin_review/test_show_audit_use_case.py
backend/tests/integration/slices/admin_review/__init__.py
backend/tests/integration/slices/admin_review/test_sqlalchemy_incident_reader.py
backend/tests/integration/slices/admin_review/test_sqlalchemy_incident_mutator.py
backend/tests/integration/slices/admin_review/test_sqlalchemy_audit_event_reader.py
backend/tests/bdd/features/admin_review.feature
backend/tests/bdd/steps/admin_review_steps.py
backend/tests/acceptance/test_admin_review_acceptance.py
```
