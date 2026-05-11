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
