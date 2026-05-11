## ADDED Requirements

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
