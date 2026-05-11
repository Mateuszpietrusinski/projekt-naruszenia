---
side: backend
change: slice-attachments
covers: [PRD-013]
---

# Capability spec — `attachments`

BDD scenarios for admin file-upload, list, and download against breach incidents.
All scenarios translate 1:1 to `pytest-bdd` `.feature` files under
`backend/tests/bdd/features/attachments.feature`.
Tags: `@PRD-013 @backend`. Every scenario is executable via `uv run pytest -m bdd`.

---

## Happy-path upload

### Scenario 01 — Admin uploads a valid PDF; attachment is created and audit event written

```gherkin
@PRD-013 @backend
Scenario: Admin uploads a 1 MB PDF to an existing incident
  Given a stored incident with public_id "AHE-2026-042"
  And an authenticated admin with id "admin-uuid-001" and IP "10.0.0.1"
  And a PDF file "evidence.pdf" of size 1 048 576 bytes whose magic bytes identify as "application/pdf"
  When the admin POSTs the file to POST /api/incidents/AHE-2026-042/attachments
  Then the response status code is 201
  And the response body contains an "id" field (UUID format)
  And the response body contains "filename_original" equal to "evidence.pdf"
  And the response body contains "mime_type" equal to "application/pdf"
  And the response body contains "size_bytes" equal to 1048576
  And exactly one "attachment" row exists in the database for incident "AHE-2026-042"
  And the stored filename on disk does NOT contain "evidence.pdf"
  And the stored filename on disk matches the pattern "<uuid4>.pdf"
  And exactly one audit_event of type "ATTACHMENT_UPLOADED" is written
  And the audit_event payload includes "filename_original" equal to "evidence.pdf"
  And the audit_event actor_id equals "admin-uuid-001"
```

---

## Authentication guard

### Scenario 02 — Upload without JWT returns 401

```gherkin
@PRD-013 @backend
Scenario: Upload request without Authorization header is rejected
  Given a stored incident with public_id "AHE-2026-042"
  And no Authorization header is present
  And a PDF file "evidence.pdf" of size 512 000 bytes
  When the request is POSTed to POST /api/incidents/AHE-2026-042/attachments
  Then the response status code is 401
  And no "attachment" row is created in the database
  And no audit_event is written
```

---

## Size limit enforcement

### Scenario 03 — Upload exceeding 10 MB is rejected with 413

```gherkin
@PRD-013 @backend
Scenario: File exceeding the 10 MB size limit is rejected
  Given a stored incident with public_id "AHE-2026-042"
  And an authenticated admin
  And a file "huge.pdf" of size 11 534 336 bytes (11 MB) with magic bytes "application/pdf"
  When the admin POSTs the file to POST /api/incidents/AHE-2026-042/attachments
  Then the response status code is 413
  And the response body contains an error message referencing the size limit
  And no "attachment" row is created in the database
  And no audit_event is written
```

---

## MIME type validation

### Scenario 04 — File with mismatched magic bytes is rejected with 415

```gherkin
@PRD-013 @backend
Scenario: File claiming application/pdf but detected as executable is rejected
  Given a stored incident with public_id "AHE-2026-042"
  And an authenticated admin
  And a file named "document.pdf" whose Content-Type header is "application/pdf"
  But whose magic bytes are detected by python-magic as "application/x-executable"
  When the admin POSTs the file to POST /api/incidents/AHE-2026-042/attachments
  Then the response status code is 415
  And the response body contains an error message referencing the disallowed MIME type
  And no "attachment" row is created in the database
  And no file is written to the attachments directory
  And no audit_event is written
```

---

## Per-incident file count limit

### Scenario 05 — Sixth file on an incident already having 5 is rejected with 409

```gherkin
@PRD-013 @backend
Scenario: Upload is rejected when the incident already has 5 attachments
  Given a stored incident with public_id "AHE-2026-042"
  And the incident already has 5 attachments
  And an authenticated admin
  And a valid PDF file "extra.pdf" of size 50 000 bytes
  When the admin POSTs the file to POST /api/incidents/AHE-2026-042/attachments
  Then the response status code is 409
  And the response body contains an error message stating "maximum number of attachments reached"
  And no new "attachment" row is created
  And no audit_event is written
```

---

## Incident not found

### Scenario 06 — Upload to a non-existent incident returns 404

```gherkin
@PRD-013 @backend
Scenario: Upload to a public_id that does not exist returns 404
  Given no incident exists with public_id "AHE-2026-999"
  And an authenticated admin
  And a valid PDF file "evidence.pdf" of size 50 000 bytes
  When the admin POSTs the file to POST /api/incidents/AHE-2026-999/attachments
  Then the response status code is 404
  And no "attachment" row is created
  And no file is written to the attachments directory
  And no audit_event is written
```

---

## List attachments

### Scenario 07 — Admin lists attachments for an incident with two attachments

```gherkin
@PRD-013 @backend
Scenario: Admin lists all attachment metadata for an incident
  Given a stored incident with public_id "AHE-2026-042"
  And the incident has 2 attachments:
    | filename_original | mime_type       | size_bytes |
    | report.pdf        | application/pdf | 204800     |
    | screenshot.png    | image/png       | 102400     |
  And an authenticated admin
  When the admin GETs /api/incidents/AHE-2026-042/attachments
  Then the response status code is 200
  And the response body is a JSON array of length 2
  And each item contains "id", "filename_original", "mime_type", "size_bytes", "uploaded_at"
  And no file bytes are present in the response body
```

---

## IDOR: list scoped to incident

### Scenario 08 — Attachments from a different incident are not returned

```gherkin
@PRD-013 @backend
Scenario: List endpoint returns only attachments belonging to the requested incident
  Given incident "AHE-2026-042" has 2 attachments
  And incident "AHE-2026-099" has 3 attachments
  And an authenticated admin
  When the admin GETs /api/incidents/AHE-2026-042/attachments
  Then the response status code is 200
  And the response body is a JSON array of length 2
  And none of the returned attachment ids belong to incident "AHE-2026-099"
```

---

## Download happy path

### Scenario 09 — Admin downloads an attachment; bytes and Content-Type are correct

```gherkin
@PRD-013 @backend
Scenario: Admin downloads an existing attachment and receives correct bytes and headers
  Given a stored incident with public_id "AHE-2026-042"
  And an attachment with id "att-uuid-001" belonging to that incident
  And the attachment has filename_original "report.pdf", mime_type "application/pdf"
  And the file bytes are available in the local file storage
  And an authenticated admin with id "admin-uuid-001" and IP "10.0.0.1"
  When the admin GETs /api/incidents/AHE-2026-042/attachments/att-uuid-001/download
  Then the response status code is 200
  And the response header "Content-Type" equals "application/pdf"
  And the response header "Content-Disposition" contains "attachment"
  And the response header "Content-Disposition" contains "report.pdf"
  And the response body bytes match the original file bytes exactly
  And exactly one audit_event of type "ATTACHMENT_DOWNLOADED" is written
  And the audit_event actor_id equals "admin-uuid-001"
  And the audit_event payload includes "attachment_id" equal to "att-uuid-001"
```

---

## Download not found

### Scenario 10 — Download of a nonexistent attachment returns 404

```gherkin
@PRD-013 @backend
Scenario: Download request for an attachment_id that does not exist returns 404
  Given a stored incident with public_id "AHE-2026-042"
  And no attachment with id "nonexistent-uuid" exists for that incident
  And an authenticated admin
  When the admin GETs /api/incidents/AHE-2026-042/attachments/nonexistent-uuid/download
  Then the response status code is 404
  And no audit_event is written
```

---

## IDOR: download from wrong incident returns 404

### Scenario 11 — Admin requests attachment_id that belongs to a different incident

```gherkin
@PRD-013 @backend
Scenario: Download is denied when attachment_id belongs to a different incident (IDOR)
  Given incident "AHE-2026-042" exists
  And incident "AHE-2026-099" exists
  And an attachment with id "att-uuid-999" belongs to incident "AHE-2026-099"
  And an authenticated admin
  When the admin GETs /api/incidents/AHE-2026-042/attachments/att-uuid-999/download
  Then the response status code is 404
  And the response body does NOT reveal that "att-uuid-999" exists on another incident
  And no audit_event is written
```

---

## Audit log — upload AND download both write events

### Scenario 12 — Both upload and download actions produce audit events with actor_id

```gherkin
@PRD-013 @backend
Scenario: Upload and download operations each write an audit event with actor information
  Given a stored incident with public_id "AHE-2026-042"
  And an authenticated admin with id "admin-uuid-002" and IP "10.0.0.2"
  And a valid PNG file "screenshot.png" of size 204 800 bytes
  When the admin uploads the file to POST /api/incidents/AHE-2026-042/attachments
  Then exactly one audit_event of type "ATTACHMENT_UPLOADED" is written
  And that audit_event has actor_id equal to "admin-uuid-002"
  And that audit_event has actor_ip equal to "10.0.0.2"
  When the admin downloads the same attachment via GET /api/incidents/AHE-2026-042/attachments/{new_id}/download
  Then exactly one audit_event of type "ATTACHMENT_DOWNLOADED" is written
  And that audit_event has actor_id equal to "admin-uuid-002"
  And that audit_event has actor_ip equal to "10.0.0.2"
  And the total audit_event count for this incident is 2 (one UPLOADED, one DOWNLOADED)
```

---

## Upload allowed MIME types — positive cases

### Scenario 13 — PNG image is accepted

```gherkin
@PRD-013 @backend
Scenario: Admin uploads a PNG image and it is accepted
  Given a stored incident with public_id "AHE-2026-042"
  And an authenticated admin
  And a file "capture.png" whose magic bytes are detected as "image/png" and size is 51 200 bytes
  When the admin POSTs the file to POST /api/incidents/AHE-2026-042/attachments
  Then the response status code is 201
  And the response body contains "mime_type" equal to "image/png"
```

---

## Upload blocked MIME type — negative case

### Scenario 14 — ZIP archive with dangerous executable content is rejected

```gherkin
@PRD-013 @backend
Scenario: Admin upload of an application/zip file is rejected as not in the allowed MIME list
  Given a stored incident with public_id "AHE-2026-042"
  And an authenticated admin
  And a file "payload.zip" whose magic bytes are detected as "application/zip"
  When the admin POSTs the file to POST /api/incidents/AHE-2026-042/attachments
  Then the response status code is 415
  And the response body error message lists the allowed file types
  And no "attachment" row is created
```

---

## Rate limiting on upload

### Scenario 15 — Upload endpoint enforces rate limit per IP

```gherkin
@PRD-013 @backend
Scenario: Upload endpoint returns 429 when rate limit is exceeded
  Given a stored incident with public_id "AHE-2026-042"
  And an authenticated admin with IP "10.0.0.5"
  And the upload rate limit is configured to 5 requests per minute
  And 5 upload requests have already been made from IP "10.0.0.5" within the last 60 seconds
  When an additional upload request is made from IP "10.0.0.5"
  Then the response status code is 429
  And the response headers contain "Retry-After" with a positive integer value
```

---

<!-- chore-quality-pass (2026-05-11) -->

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
