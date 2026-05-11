---
side: backend
covers:
  - PRD-016
  - PRD-019
  - PRD-020
  - PRD-025
---

# Capability spec — `audit-log`

Read access to the audit event register and lifecycle enforcement via scheduled
jobs. All scenarios translate 1:1 to pytest-bdd `.feature` files under
`backend/tests/bdd/features/audit_log.feature`. Tags drive
`scripts/check_prd_traceability.py`. Every scenario is executable via
`uv run pytest -m bdd`.

---

## Happy path — List with filters

### Scenario 01 — Admin retrieves audit events filtered by event_type

```gherkin
@PRD-019 @PRD-020 @backend
Scenario: Admin lists audit events filtered by event_type
  Given the database contains 10 audit_event rows of type "INCIDENT_CREATED"
  And the database contains 5 audit_event rows of type "STATUS_CHANGED"
  And the admin has a valid JWT access token
  When GET /api/audit-events?event_type=INCIDENT_CREATED&limit=20&offset=0
  Then the response status code is 200
  And the response body contains "total" equal to 10
  And every item in "items" has "event_type" equal to "INCIDENT_CREATED"
  And no item with "event_type" equal to "STATUS_CHANGED" appears in "items"
```

### Scenario 02 — Admin retrieves audit events filtered by date range

```gherkin
@PRD-019 @PRD-020 @backend
Scenario: Admin lists audit events within a date range
  Given the database contains 3 audit_event rows with occurred_at on "2026-05-01"
  And the database contains 4 audit_event rows with occurred_at on "2026-05-10"
  And the admin has a valid JWT access token
  When GET /api/audit-events?date_from=2026-05-01T00:00:00Z&date_to=2026-05-01T23:59:59Z&limit=50&offset=0
  Then the response status code is 200
  And the response body contains "total" equal to 3
  And every item in "items" has occurred_at on "2026-05-01"
```

### Scenario 03 — Admin retrieves audit events filtered by incident_id

```gherkin
@PRD-019 @PRD-020 @backend
Scenario: Admin lists audit events for a specific incident
  Given incident "inc-uuid-A" exists with 3 related audit_event rows
  And incident "inc-uuid-B" exists with 2 related audit_event rows
  And the admin has a valid JWT access token
  When GET /api/audit-events?incident_id=inc-uuid-A&limit=50&offset=0
  Then the response status code is 200
  And the response body contains "total" equal to 3
  And every item in "items" has "incident_id" equal to "inc-uuid-A"
```

---

## Authentication guard

### Scenario 04 — Request without JWT is rejected

```gherkin
@PRD-020 @backend
Scenario: Unauthenticated request to audit event list is rejected
  Given no Authorization header is present
  When GET /api/audit-events
  Then the response status code is 401
  And the response body contains "detail" indicating authentication is required
  And no audit event data is disclosed
```

---

## Pagination

### Scenario 05 — Paginated list respects limit and offset

```gherkin
@PRD-020 @backend
Scenario: Paginated audit event list honours limit and offset parameters
  Given the database contains 30 audit_event rows with no filter applied
  And the admin has a valid JWT access token
  When GET /api/audit-events?limit=10&offset=0
  Then the response status code is 200
  And the response body contains "total" equal to 30
  And the response body contains exactly 10 items in "items"
  When GET /api/audit-events?limit=10&offset=20
  Then the response status code is 200
  And the response body contains exactly 10 items in "items"
  And the items are the last 10 rows ordered by occurred_at DESC
```

---

## CSV export

### Scenario 06 — Admin exports audit events as CSV

```gherkin
@PRD-019 @PRD-020 @backend
Scenario: Admin exports audit events as a CSV file
  Given the database contains 5 audit_event rows matching no filter
  And the admin has a valid JWT access token
  When GET /api/audit-events.csv
  Then the response status code is 200
  And the response Content-Type header is "text/csv"
  And the response Content-Disposition header contains "attachment"
  And the response Content-Disposition header contains "audit-events.csv"
  And the CSV body has a header row with columns: id, event_type, actor_id, actor_ip, incident_id, occurred_at, payload
  And the CSV body has exactly 5 data rows
  And each data row corresponds to one audit_event from the database
```

---

## Anonymisation job — actor_ip on audit_event

### Scenario 07 — Audit event older than 72h has actor_ip anonymised

```gherkin
@PRD-016 @backend
Scenario: anonymise_old_ips sets audit_event.actor_ip to NULL for rows older than 72 hours
  Given an audit_event row with actor_ip="203.0.113.42" and occurred_at = now - 73 hours
  When the anonymise_old_ips job runs with now=<current UTC time> and dry_run=False
  Then the audit_event row has actor_ip equal to NULL
  And exactly one new audit_event of type "IP_ANONYMISED" is written
  And the IP_ANONYMISED event payload contains "anonymised_count" greater than or equal to 1
```

### Scenario 08 — Incident older than 72h has reporter_ip anonymised

```gherkin
@PRD-016 @backend
Scenario: anonymise_old_ips sets incident.reporter_ip to NULL for rows older than 72 hours
  Given an incident row with reporter_ip="10.0.0.99" and created_at = now - 80 hours
  When the anonymise_old_ips job runs with now=<current UTC time> and dry_run=False
  Then the incident row has reporter_ip equal to NULL
  And exactly one new audit_event of type "IP_ANONYMISED" is written
  And the IP_ANONYMISED event payload contains "anonymised_count" greater than or equal to 1
```

---

## Anonymisation job — row within grace period is untouched

### Scenario 09 — Audit event newer than 72h is NOT anonymised

```gherkin
@PRD-016 @backend
Scenario: anonymise_old_ips leaves actor_ip intact for rows younger than 72 hours
  Given an audit_event row with actor_ip="198.51.100.7" and occurred_at = now - 24 hours
  When the anonymise_old_ips job runs with now=<current UTC time> and dry_run=False
  Then the audit_event row still has actor_ip equal to "198.51.100.7"
  And no IP_ANONYMISED audit_event is written for this row
```

---

## Anonymisation job — dry-run mode

### Scenario 10 — Anonymisation dry-run returns count but changes nothing

```gherkin
@PRD-016 @backend
Scenario: anonymise_old_ips dry_run=True reports the count without mutating data
  Given 4 audit_event rows with non-null actor_ip and occurred_at older than 72 hours
  And 2 incident rows with non-null reporter_ip and created_at older than 72 hours
  When the anonymise_old_ips job runs with dry_run=True
  Then the job result contains "affected_count" equal to 6
  And the job result contains "dry_run" equal to True
  And all 4 audit_event rows still have their original actor_ip values
  And both incident rows still have their original reporter_ip values
```

---

## Retention job — row older than 12 months is deleted

### Scenario 11 — enforce_retention deletes old audit events and incidents

```gherkin
@PRD-025 @backend
Scenario: enforce_retention deletes audit_event and incident rows older than 12 months
  Given an incident row with created_at = now - 13 months
  And 2 audit_event rows linked to that incident with occurred_at = now - 13 months
  When the enforce_retention job runs with now=<current UTC time> and dry_run=False
  Then the incident row no longer exists in the database
  And both audit_event rows no longer exist in the database
  And exactly one new row exists in archival_deletion_log
  And the archival_deletion_log row has deleted_count greater than or equal to 3
  And the archival_deletion_log row has retention_period_days equal to 365
  And the archival_deletion_log row has executed_by equal to "system"
  And one audit_event of type "ARCHIVAL_DELETION" is written with the deleted_count in payload
```

---

## Retention job — row younger than 12 months survives

### Scenario 12 — enforce_retention does not delete recent records

```gherkin
@PRD-025 @backend
Scenario: enforce_retention leaves incident and audit_event rows younger than 12 months intact
  Given an incident row with created_at = now - 6 months
  And 2 audit_event rows linked to that incident with occurred_at = now - 6 months
  When the enforce_retention job runs with now=<current UTC time> and dry_run=False
  Then the incident row still exists in the database
  And both audit_event rows still exist in the database
```

---

## Retention job — dry-run mode

### Scenario 13 — enforce_retention dry_run=True reports count without deleting

```gherkin
@PRD-025 @backend
Scenario: enforce_retention dry_run=True reports deletion count without mutating data
  Given 2 incident rows with created_at older than 12 months
  And 5 audit_event rows with occurred_at older than 12 months
  When the enforce_retention job runs with dry_run=True
  Then the job result contains "dry_run" equal to True
  And the job result contains "affected_count" greater than or equal to 7
  And all 2 incident rows still exist in the database
  And all 5 audit_event rows still exist in the database
  And no new row is inserted into archival_deletion_log
```

---

## archival_deletion_log immutability

### Scenario 14 — No DELETE or PATCH endpoint exists for archival_deletion_log

```gherkin
@PRD-019 @PRD-020 @backend
Scenario: archival_deletion_log rows cannot be deleted or modified via API
  Given the admin has a valid JWT access token
  When the admin attempts DELETE /api/audit-events/archival-log/<any-id>
  Then the response status code is 404
  And no archival_deletion_log row is removed
  When the admin attempts PATCH /api/audit-events/archival-log/<any-id> with any payload
  Then the response status code is 404
  And no archival_deletion_log row is modified
```

---

<!-- chore-quality-pass (2026-05-11) -->

### Requirement: Retention scheduler preserves audit_event rows; nulls only personal-data columns on incident

When the retention scheduler runs against an incident older than the configured retention window, it SHALL:
1. Set every personal-data column on `incident` to NULL (enumerated in design.md §D4).
2. Leave every non-personal-data column on `incident` unchanged (id, public_id, status, report_date, report_type, breach_type, severity, version, supervisory_authority_notified, supervisory_notification_date, etc.).
3. NOT delete any `audit_event` row.
4. Write exactly one new `audit_event` row of type `ARCHIVAL_PERSONAL_DATA_ERASED` per purged incident, with payload `{"erased_columns": [<list of column names>]}` and `actor_id=NULL`, `actor_ip=NULL` (system action).

This change directly implements Art. 33 ust. 5 RODO: the breach register survives, only the personal data does not.

#### Scenario: Retention pass on a 13-month-old incident preserves audit trail

- **WHEN** an `incident` exists whose `report_date` is 13 months ago AND its retention window is 12 months
- **AND** the retention scheduler runs
- **THEN** the `incident` row is NOT deleted
- **AND** the columns `reporter_first_name`, `reporter_last_name`, `reporter_email`, `reporter_phone`, `incident_summary`, `incident_description`, `notification_delay_reason`, `breach_cause_detail`, `risk_justification`, `consequences_description`, `containment_measures`, `remediation_measures`, `communication_with_subjects`, `subjects_notification_reason`, `dpo_name`, `dpo_email`, `dpo_phone`, `controller_contact_name`, `controller_contact_email`, `reporter_ip` are ALL NULL
- **AND** the columns `id`, `public_id`, `status`, `report_date`, `version` are unchanged
- **AND** every existing `audit_event` row for the incident remains intact (count preserved)
- **AND** exactly one new `audit_event` of type `ARCHIVAL_PERSONAL_DATA_ERASED` is appended

#### Scenario: ARCHIVAL_PERSONAL_DATA_ERASED payload lists erased columns

- **WHEN** the retention pass anonymises an incident
- **THEN** the new audit event has `event_type = "ARCHIVAL_PERSONAL_DATA_ERASED"`
- **AND** `payload.erased_columns` is a JSON array containing the exact column names that were nulled
- **AND** `actor_id` is NULL
- **AND** `actor_ip` is NULL

#### Scenario: Retention dry-run reports the planned diff without writing

- **WHEN** the retention pass runs with `--dry-run`
- **THEN** no row is mutated AND no audit event is written
- **AND** the job logs a line per candidate incident with the list of columns it would null
- **AND** the job exits 0

---

### Requirement: ATTACHMENT_DOWNLOADED is a first-class audit event_type

The kernel `AuditEventType` enum SHALL include `ATTACHMENT_DOWNLOADED` and `ARCHIVAL_PERSONAL_DATA_ERASED`. Every slice that today writes `event_type='INCIDENT_UPDATED'` with `payload.kind='ATTACHMENT_DOWNLOADED'` SHALL instead write `event_type='ATTACHMENT_DOWNLOADED'` directly. The admin timeline UI reads BOTH `event_type` and the legacy `payload.kind` so historical rows continue to render correctly.

#### Scenario: Downloading an attachment writes the first-class event_type

- **WHEN** an authenticated admin downloads an attachment via `GET /api/incidents/{public_id}/attachments/{attachment_id}/download`
- **AND** the request succeeds
- **THEN** exactly one `audit_event` row is appended
- **AND** the row's `event_type` column equals `"ATTACHMENT_DOWNLOADED"` (not `"INCIDENT_UPDATED"`)
- **AND** the row's `payload` includes the attachment's `id` and `original_filename`

#### Scenario: Auditor SQL query by event_type finds all download events

- **WHEN** an auditor runs `SELECT count(*) FROM audit_event WHERE event_type = 'ATTACHMENT_DOWNLOADED'`
- **AND** five distinct downloads have occurred since deploy
- **THEN** the count returned is 5
