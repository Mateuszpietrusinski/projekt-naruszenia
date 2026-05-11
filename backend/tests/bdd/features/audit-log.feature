Feature: Audit log read endpoints + lifecycle enforcement
  Read access to the audit register and lifecycle enforcement via scheduled
  jobs. Translates the 14 scenarios from
  openspec/changes/slice-audit-log/specs/audit-log.md (now archive-ready).

  @PRD-019 @PRD-020 @backend
  Scenario: Admin lists audit events filtered by event_type
    Given the audit-log slice is wired with 10 INCIDENT_CREATED rows and 5 STATUS_CHANGED rows
    And the admin has a valid JWT access token
    When the admin requests audit events with event_type "INCIDENT_CREATED"
    Then the response status is 200
    And the JSON total equals 10
    And every item has event_type "INCIDENT_CREATED"

  @PRD-019 @PRD-020 @backend
  Scenario: Admin lists audit events within a date range
    Given the audit-log slice is wired with 3 rows on day "2026-05-01" and 4 on "2026-05-10"
    And the admin has a valid JWT access token
    When the admin requests audit events with date range "2026-05-01" to "2026-05-01T23:59:59"
    Then the response status is 200
    And the JSON total equals 3

  @PRD-019 @PRD-020 @backend
  Scenario: Admin lists audit events for a specific incident
    Given the audit-log slice has rows for two incidents with counts 3 and 2
    And the admin has a valid JWT access token
    When the admin requests audit events for the first incident
    Then the response status is 200
    And the JSON total equals 3

  @PRD-020 @backend
  Scenario: Unauthenticated list request is rejected
    Given the audit-log slice is wired with admin auth enforced
    And no Authorization header is supplied
    When the admin requests audit events with event_type "ANY"
    Then the response status is 401

  @PRD-020 @backend
  Scenario: Paginated list respects limit and offset
    Given the audit-log slice is wired with 30 audit_event rows
    And the admin has a valid JWT access token
    When the admin requests audit events with limit 10 and offset 0
    Then the response status is 200
    And the JSON items has 10 rows
    When the admin requests audit events with limit 10 and offset 20
    Then the response status is 200
    And the JSON items has 10 rows

  @PRD-019 @PRD-020 @backend
  Scenario: Admin exports audit events as CSV
    Given the audit-log slice is wired with 5 audit_event rows
    And the admin has a valid JWT access token
    When the admin requests the audit events CSV export
    Then the response status is 200
    And the Content-Type header is "text/csv; charset=utf-8"
    And the Content-Disposition header contains "audit-events.csv"
    And the CSV header row matches the expected columns
    And the CSV body has 5 data rows

  @PRD-016 @backend
  Scenario: anonymise_old_ips sets audit_event.actor_ip to NULL for stale rows
    Given the anonymisation job has 1 stale audit_event row with non-null actor_ip
    And the anonymisation job has 0 stale incident rows
    When the anonymise_old_ips job runs non-dry-run at the current UTC time
    Then the job result affected_count is at least 1
    And one IP_ANONYMISED audit_event is appended

  @PRD-016 @backend
  Scenario: anonymise_old_ips sets incident.reporter_ip to NULL for stale incidents
    Given the anonymisation job has 0 stale audit_event rows
    And the anonymisation job has 1 stale incident row with non-null reporter_ip
    When the anonymise_old_ips job runs non-dry-run at the current UTC time
    Then the job result affected_count is at least 1
    And one IP_ANONYMISED audit_event is appended

  @PRD-016 @backend
  Scenario: anonymise_old_ips leaves rows within the grace period untouched
    Given the anonymisation job has 0 stale audit_event rows
    And the anonymisation job has 0 stale incident rows
    When the anonymise_old_ips job runs non-dry-run at the current UTC time
    Then the job result affected_count is exactly 0
    And one IP_ANONYMISED audit_event is appended

  @PRD-016 @backend
  Scenario: anonymise_old_ips dry-run reports a count without mutating
    Given the anonymisation job has 4 stale audit_event rows
    And the anonymisation job has 2 stale incident rows
    When the anonymise_old_ips job runs dry-run at the current UTC time
    Then the job result affected_count is exactly 6
    And the job result is dry-run
    And no audit event is appended

  @PRD-025 @backend
  Scenario: enforce_retention nulls personal data on stale incidents and preserves audit rows
    Given the retention job has 3 old incidents and the audit_event table is preserved
    When the enforce_retention job runs non-dry-run at the current UTC time
    Then the job result affected_count is exactly 3
    And one archival_deletion_log entry is recorded
    And the archival entry has executed_by "system"
    And the archival entry has retention_period_days 365
    And three ARCHIVAL_PERSONAL_DATA_ERASED audit_events are appended
    And no audit_event row is deleted by the retention pass

  @PRD-025 @backend
  Scenario: enforce_retention does not touch incidents within the retention window
    Given the retention job has 0 old incidents
    When the enforce_retention job runs non-dry-run at the current UTC time
    Then the job result affected_count is exactly 0
    And one archival_deletion_log entry is recorded
    And no audit event is appended

  @PRD-025 @backend
  Scenario: enforce_retention dry-run reports candidate count without mutating
    Given the retention job has 5 old incidents
    When the enforce_retention job runs dry-run at the current UTC time
    Then the job result affected_count is exactly 5
    And the job result is dry-run
    And no archival_deletion_log entry is recorded
    And no audit event is appended

  @PRD-025 @backend
  Scenario: each ARCHIVAL_PERSONAL_DATA_ERASED audit event lists the erased columns
    Given the retention job has 1 old incident
    When the enforce_retention job runs non-dry-run at the current UTC time
    Then the appended ARCHIVAL_PERSONAL_DATA_ERASED audit event payload includes "erased_columns"
    And the appended ARCHIVAL_PERSONAL_DATA_ERASED audit event has actor_id null
    And the appended ARCHIVAL_PERSONAL_DATA_ERASED audit event has actor_ip null

  @PRD-025 @backend
  Scenario: retention pass on a 13-month-old incident preserves the audit trail
    Given the retention job has 1 old incident with 4 existing audit_event rows
    When the enforce_retention job runs non-dry-run at the current UTC time
    Then the 4 existing audit_event rows for the incident remain intact
    And exactly one ARCHIVAL_PERSONAL_DATA_ERASED audit_event is appended

  @PRD-025 @backend
  Scenario: retention dry-run logs the planned diff and exits cleanly
    Given the retention job has 2 old incidents
    When the enforce_retention job runs dry-run at the current UTC time
    Then the job result is dry-run
    And no incident's personal-data columns are nulled
    And no audit event is appended

  @PRD-019 @PRD-020 @backend
  Scenario: No DELETE or PATCH endpoint exists for the audit register
    Given the audit-log slice is wired with admin auth enforced
    And the admin has a valid JWT access token
    When the admin sends a DELETE request to "/api/audit-events/00000000-0000-0000-0000-000000000000"
    Then the response status is 404
    When the admin sends a PATCH request to "/api/audit-events/00000000-0000-0000-0000-000000000000"
    Then the response status is 404
