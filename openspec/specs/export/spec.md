---
side: backend
change: slice-export
covers: [PRD-014, PRD-015]
---

# Capability spec — `export`

BDD scenarios for the admin CSV register dump and the per-incident UODO ZSI PDF draft.
All scenarios translate 1:1 to `pytest-bdd` `.feature` files under
`backend/tests/bdd/features/export.feature`. Every scenario is executable via
`uv run pytest -m bdd`.

Tags: `@PRD-014` for CSV scenarios, `@PRD-015` for PDF scenarios, plus `@backend`.

---

## CSV happy path

### Scenario 01 — Admin downloads CSV with one row per incident

```gherkin
@PRD-014 @backend
Scenario: Admin exports the full register as CSV
  Given 3 stored incidents:
    | public_id      | status     | report_type | reporter_email          |
    | AHE-2026-001   | SUBMITTED  | IDENTIFIED  | admin@example.org       |
    | AHE-2026-002   | IN_REVIEW  | ANONYMOUS   | NULL                    |
    | AHE-2026-042   | CLOSED     | IDENTIFIED  | dpo@example.org         |
  And an authenticated admin with id "admin-uuid-001" and IP "10.0.0.1"
  When the admin GETs /api/incidents/export.csv
  Then the response status code is 200
  And the response header "Content-Type" starts with "text/csv"
  And the response header "Content-Disposition" contains "attachment"
  And the response header "Content-Disposition" contains "incident-register-"
  And the first response line equals "public_id,status,report_type,report_date,incident_occurred_date,reporter_email,affected_persons_count,breach_type,risk_level,supervisory_authority_notified"
  And the response body contains exactly 4 lines (1 header + 3 data rows)
  And exactly one audit_event of type "EXPORT_CSV" is written
  And the audit_event payload includes "row_count" equal to 3
  And the audit_event actor_id equals "admin-uuid-001"
  And the audit_event actor_ip equals "10.0.0.1"
```

---

## CSV anonymisation

### Scenario 02 — Anonymous reports render reporter_email as "[anonymous]"

```gherkin
@PRD-014 @backend
Scenario: Anonymous reports mask the reporter email in the CSV
  Given a stored incident "AHE-2026-002" with report_type "ANONYMOUS" and reporter_email NULL
  And an authenticated admin
  When the admin GETs /api/incidents/export.csv
  Then the response status code is 200
  And the CSV row for "AHE-2026-002" has reporter_email equal to "[anonymous]"
  And no other row's reporter_email is "[anonymous]"
```

---

## CSV authentication guard

### Scenario 03 — Request without admin JWT returns 401

```gherkin
@PRD-014 @backend
Scenario: CSV export without Authorization header is rejected
  Given 5 stored incidents
  And no Authorization header is present
  When the request is sent to GET /api/incidents/export.csv
  Then the response status code is 401
  And no audit_event of type "EXPORT_CSV" is written
```

---

## CSV empty register

### Scenario 04 — Empty register returns header row + audit event with row_count 0

```gherkin
@PRD-014 @backend
Scenario: Export of an empty register returns only the header row
  Given the incident table is empty
  And an authenticated admin
  When the admin GETs /api/incidents/export.csv
  Then the response status code is 200
  And the response body has exactly 1 line (the header row)
  And exactly one audit_event of type "EXPORT_CSV" is written
  And the audit_event payload includes "row_count" equal to 0
```

---

## CSV multi-value formatting

### Scenario 05 — Multi-value breach_type joins with semicolons

```gherkin
@PRD-014 @backend
Scenario: Multi-valued breach_type is rendered as a semicolon-joined string
  Given a stored incident "AHE-2026-077" with breach_type ["CONFIDENTIALITY", "INTEGRITY"]
  And an authenticated admin
  When the admin GETs /api/incidents/export.csv
  Then the CSV row for "AHE-2026-077" has breach_type equal to "CONFIDENTIALITY;INTEGRITY"
```

---

## PDF happy path

### Scenario 06 — Admin downloads UODO ZSI draft for a complete incident

```gherkin
@PRD-015 @backend
Scenario: Admin generates the UODO ZSI PDF draft for one incident
  Given a stored incident "AHE-2026-042" with all sections filled
  And an authenticated admin with id "admin-uuid-001" and IP "10.0.0.1"
  When the admin GETs /api/incidents/AHE-2026-042/export-uodo-draft.pdf
  Then the response status code is 200
  And the response header "Content-Type" equals "application/pdf"
  And the response header "Content-Disposition" contains "attachment"
  And the response header "Content-Disposition" contains "uodo-draft-AHE-2026-042.pdf"
  And the response body bytes start with "%PDF"
  And exactly one audit_event of type "EXPORT_UODO_DRAFT" is written
  And the audit_event payload includes "incident_public_id" equal to "AHE-2026-042"
  And the audit_event actor_id equals "admin-uuid-001"
```

---

## PDF section coverage

### Scenario 07 — Rendered PDF includes the five UODO ZSI section headings

```gherkin
@PRD-015 @backend
Scenario: The PDF renderer is called with the five mandated UODO ZSI sections
  Given a stored incident "AHE-2026-042" with all sections filled
  And an authenticated admin
  When the admin GETs /api/incidents/AHE-2026-042/export-uodo-draft.pdf
  Then the PdfRenderer received a UodoDraftDocument whose sections include keys:
    | section_key            |
    | dane_administratora    |
    | charakter_naruszenia   |
    | kategorie_danych       |
    | ocena_ryzyka           |
    | dzialania_naprawcze    |
  And the document's public_id equals "AHE-2026-042"
  And the document's generated_at equals the frozen clock value
```

---

## PDF unknown incident

### Scenario 08 — Unknown public_id returns 404 with no audit event

```gherkin
@PRD-015 @backend
Scenario: PDF request for an unknown incident returns 404
  Given no incident exists with public_id "AHE-2026-999"
  And an authenticated admin
  When the admin GETs /api/incidents/AHE-2026-999/export-uodo-draft.pdf
  Then the response status code is 404
  And the response body contains "Incident not found"
  And no audit_event of type "EXPORT_UODO_DRAFT" is written
```

---

## PDF authentication guard

### Scenario 09 — PDF request without admin JWT returns 401

```gherkin
@PRD-015 @backend
Scenario: PDF export without Authorization header is rejected
  Given a stored incident "AHE-2026-042"
  And no Authorization header is present
  When the request is sent to GET /api/incidents/AHE-2026-042/export-uodo-draft.pdf
  Then the response status code is 401
  And no audit_event of type "EXPORT_UODO_DRAFT" is written
```

---

## PDF footer

### Scenario 10 — PDF footer contains the generation timestamp

```gherkin
@PRD-015 @backend
Scenario: PDF footer renders the generated_at timestamp in ISO-8601 UTC
  Given a stored incident "AHE-2026-042"
  And the system clock is frozen at "2026-05-11T14:22:00+00:00"
  And an authenticated admin
  When the admin GETs /api/incidents/AHE-2026-042/export-uodo-draft.pdf
  Then the PdfRenderer received a UodoDraftDocument whose generated_at equals "2026-05-11T14:22:00+00:00"
  And the rendered template (pre-PDF) contains the substring "2026-05-11T14:22:00"
  And the rendered template contains the substring "Generated by"
```

---

## Both endpoints: idempotency

### Scenario 11 — Two consecutive CSV exports yield two separate audit events

```gherkin
@PRD-014 @backend
Scenario: Each CSV export writes its own audit event
  Given 1 stored incident
  And an authenticated admin
  When the admin GETs /api/incidents/export.csv twice in succession
  Then both responses have status 200
  And exactly two audit_events of type "EXPORT_CSV" are written
  And both audit_events have payload "row_count" equal to 1
```

---

## Both endpoints: no persisted artefacts

### Scenario 12 — Successful exports leave no files on disk

```gherkin
@PRD-014 @PRD-015 @backend
Scenario: Export endpoints do not write export artefacts to the filesystem
  Given a stored incident "AHE-2026-042"
  And the attachments storage directory contents are recorded
  And an authenticated admin
  When the admin GETs /api/incidents/export.csv
  And the admin GETs /api/incidents/AHE-2026-042/export-uodo-draft.pdf
  Then the attachments storage directory contents are unchanged
  And no temporary file path appears under "/tmp/export*"
```

---

<!-- chore-quality-pass (2026-05-11) -->

### Requirement: CSV export escapes cells starting with formula-prefix characters

The CSV register builder SHALL prefix any cell value whose first character is one of `=`, `+`, `-`, `@`, `\t`, `\r` with a single `'` (apostrophe) before emission. This follows OWASP "CSV Injection" mitigation guidance and prevents arbitrary formula evaluation when the file is opened in Microsoft Excel, LibreOffice Calc, or Google Sheets. The escape SHALL apply uniformly to every column, not only to admin-typed free-text fields, because future schema additions can introduce new free-text columns and a column-by-column allowlist is easy to forget.

#### Scenario: An admin note starting with = is escaped on export

- **WHEN** an incident has `internal_note = "=cmd|'/c calc'!A1"`
- **AND** the admin requests `GET /api/incidents/export.csv`
- **THEN** the response is HTTP 200 with `Content-Type: text/csv`
- **AND** the corresponding cell in the CSV body is exactly `"'=cmd|'/c calc'!A1"` (apostrophe prefix preserved through CSV quoting)
- **AND** opening the file in Excel renders the cell as text starting with `=`, NOT as a formula

#### Scenario: Cells with safe leading characters are not modified

- **WHEN** an incident has `org_name = "ACME Sp. z o.o."`
- **THEN** the CSV cell is exactly `"ACME Sp. z o.o."` with no apostrophe prefix

#### Scenario: ISO date-like cells starting with a digit are not modified

- **WHEN** the row's `report_date` formats to `"2026-05-11T10:00:00+00:00"`
- **THEN** the CSV cell is unchanged (the leading character is a digit, not a formula-prefix character)

---

### Requirement: Export endpoints are rate-limited per authenticated session

`GET /api/incidents/export.csv` AND `GET /api/incidents/{public_id}/export-uodo-draft.pdf` SHALL be decorated with the project's slowapi limiter at 30 requests per minute per client IP in production (300/minute in development). A request that exceeds the limit SHALL receive HTTP 429 with `Retry-After` header and `{"detail":"rate_limited"}` body, AND SHALL NOT trigger the underlying export use case (no `EXPORT_*` audit event written for the throttled attempt).

#### Scenario: 31 CSV exports in one minute — 31st is throttled

- **WHEN** an authenticated admin issues 30 `GET /api/incidents/export.csv` requests within a 60-second window
- **AND** the 31st request from the same client IP arrives within the same window
- **THEN** the 31st response is HTTP 429
- **AND** the response carries a `Retry-After` header
- **AND** the body is `{"detail":"rate_limited"}`
- **AND** no `EXPORT_REGISTER_CSV` audit event is written for the 31st attempt

#### Scenario: PDF export shares the same per-IP bucket

- **WHEN** an admin has exhausted the 30/minute budget via CSV exports
- **AND** a 31st request arrives at the PDF endpoint within the same window
- **THEN** the PDF request also receives HTTP 429 (the bucket is per-IP, not per-endpoint)
