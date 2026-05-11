## ADDED Requirements

### Requirement: Slice has executable BDD coverage at backend/tests/bdd/features/attachments.feature

The `attachments` slice SHALL have a dedicated Gherkin feature file under `backend/tests/bdd/features/attachments.feature` executed by `pytest-bdd`. The file SHALL cover at minimum these PRD-traceable cases: happy-path upload (PRD-013), MIME-spoof rejection (PRD-013), size-cap rejection (PRD-013), filename traversal rejection (PRD-013), per-incident total-size cap (PRD-013), soft-hide with audit (PRD-036), and un-hide with audit (PRD-036). Each scenario SHALL carry the `@PRD-013` or `@PRD-036` tag for the traceability gate.

#### Scenario: pytest-bdd discovers the attachments feature file

- **WHEN** `pytest -m bdd backend/tests/bdd/features/attachments.feature` is executed
- **THEN** the runner reports a non-zero scenario count
- **AND** every scenario has at least one `@PRD-###` tag

#### Scenario: PRD-013 has at least four scenarios across happy path and rejection paths

- **WHEN** the runner is invoked with `pytest -m bdd -k "@PRD-013"`
- **THEN** at least four scenarios from `attachments.feature` are collected
- **AND** they cover, at minimum: a 201 happy upload, a 415 MIME spoof rejection, a 413 size-cap rejection, and a 422 filename traversal rejection

#### Scenario: PRD-036 has at least two scenarios for hide / un-hide audit fan-out

- **WHEN** the runner is invoked with `pytest -m bdd -k "@PRD-036"`
- **THEN** at least two scenarios from `attachments.feature` are collected
- **AND** one asserts that hiding writes exactly one `audit_event` of `event_type=ATTACHMENT_HIDDEN`
- **AND** one asserts that un-hiding writes exactly one `audit_event` of `event_type=ATTACHMENT_UNHIDDEN`

---

### Requirement: Download endpoint writes event_type=ATTACHMENT_DOWNLOADED

The `GET /api/incidents/{public_id}/attachments/{attachment_id}/download` use case SHALL append an `audit_event` row with `event_type = "ATTACHMENT_DOWNLOADED"` (not `"INCIDENT_UPDATED"`). The payload SHALL include `attachment_id` and `original_filename`. This requirement complements the kernel-side enum change documented in the `audit-log` delta.

#### Scenario: Successful download appends ATTACHMENT_DOWNLOADED audit event

- **WHEN** an authenticated admin issues `GET /api/incidents/AHE-2026-001/attachments/<id>/download`
- **AND** the response is HTTP 200 with `Content-Type: application/pdf`
- **THEN** the `audit_event` table gains exactly one row whose `event_type` column is the string `"ATTACHMENT_DOWNLOADED"`
- **AND** the row's `payload->>'attachment_id'` matches the requested id
- **AND** the row's `payload->>'original_filename'` is the attachment's stored original filename
