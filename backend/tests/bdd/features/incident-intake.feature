Feature: Incident intake — public breach-report submission
  Executable scenarios for ``POST /api/incidents``. Translated 1:1 from
  ``openspec/changes/slice-incident-intake/specs/incident-intake.md``.

  @PRD-001 @PRD-002 @PRD-003 @PRD-005 @backend
  Scenario: Anonymous reporter submits a valid complete breach report
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    When the reporter submits the form
    Then the response status code is 201
    And the response body contains a public_id matching "AHE-\d{4}-\d{3}"
    And the response status field is "SUBMITTED"
    And the saved record reporter_first_name is null
    And the saved record reporter_email is null

  @PRD-001 @PRD-002 @PRD-003 @PRD-005 @backend
  Scenario: Identified reporter submits a valid complete breach report
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid identified payload with email "anna.kowalska@example.com"
    When the reporter submits the form
    Then the response status code is 201
    And the response body contains a public_id matching "AHE-\d{4}-\d{3}"
    And the saved record reporter_email is "anna.kowalska@example.com"
    And the saved record reporter_anonymous is false

  @PRD-003 @PRD-004 @backend
  Scenario: Reporter submits a preliminary breach report
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets report_type to "PRELIMINARY"
    When the reporter submits the form
    Then the response status code is 201
    And the response status field is "SUBMITTED"

  @PRD-001 @PRD-003 @backend
  Scenario: Submission is rejected when breach_type is absent
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter omits the field "breach_type"
    When the reporter submits the form
    Then the response status code is 422

  @PRD-003 @backend
  Scenario: Submission is rejected when affected_persons_count_estimate is negative
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets affected_persons_count_estimate to "-1"
    When the reporter submits the form
    Then the response status code is 422

  @PRD-003 @backend
  Scenario: Submission is rejected when affected_persons_count_estimate is "duzo"
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets affected_persons_count_estimate to "duzo"
    When the reporter submits the form
    Then the response status code is 422

  @PRD-003 @PRD-030 @backend
  Scenario: Submission is rejected when breach_cause OTHER lacks detail
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets breach_cause to "OTHER"
    And the reporter omits the field "breach_cause_detail"
    When the reporter submits the form
    Then the response status code is 422

  @PRD-003 @PRD-030 @backend
  Scenario: Submission succeeds when breach_cause OTHER includes detail
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets breach_cause to "OTHER"
    And the reporter sets breach_cause_detail to "Awaria dostawcy chmury"
    When the reporter submits the form
    Then the response status code is 201

  @PRD-002 @PRD-032 @backend
  Scenario: Anonymous submission rejected when reporter_email is provided
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets reporter_email to "anon@example.com"
    When the reporter submits the form
    Then the response status code is 422

  @PRD-002 @PRD-032 @backend
  Scenario: Identified submission rejected when reporter_email is missing
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid identified payload with email "anna@example.com"
    And the reporter omits the field "reporter_email"
    When the reporter submits the form
    Then the response status code is 422

  @PRD-003 @PRD-029 @backend
  Scenario: Late submission rejected without delay reason
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets incident_detected_date 5 days before today
    When the reporter submits the form
    Then the response status code is 422

  @PRD-003 @PRD-029 @backend
  Scenario: Late submission accepted with delay reason
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets incident_detected_date 5 days before today
    And the reporter sets notification_delay_reason to "Trwalo dochodzenie wewnetrzne wymagajace ustalenia zakresu"
    When the reporter submits the form
    Then the response status code is 201

  @PRD-013 @backend
  Scenario: HEALTH data with 1500 persons yields HIGH or VERY_HIGH risk
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets affected_data_categories to "HEALTH"
    And the reporter sets affected_persons_count_estimate to "1500"
    And the reporter sets special_categories_art9 to true
    When the reporter submits the form
    Then the response status code is 201
    And the response computed_risk_level is HIGH or VERY_HIGH

  @PRD-013 @backend
  Scenario: Contact data with few persons yields LOW risk
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets affected_data_categories to "CONTACT"
    And the reporter sets affected_persons_count_estimate to "5"
    And the reporter sets data_encrypted to true
    When the reporter submits the form
    Then the response status code is 201
    And the response computed_risk_level is "LOW"

  @PRD-005 @backend
  Scenario: public_id matches the AHE-YYYY-NNN format
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    When the reporter submits the form
    Then the response status code is 201
    And the response body contains a public_id matching "^AHE-\d{4}-\d{3}$"

  @PRD-005 @backend
  Scenario: Sequence number increments for two consecutive reports
    Given the public incident submission endpoint is mounted with a fresh repository
    And the reporter prepares a valid anonymous payload
    When the reporter submits the form
    Then the response public_id ends with "-001"
    When the reporter submits the form again
    Then the response public_id ends with "-002"

  @PRD-003 @backend
  Scenario: Successful submission publishes one IncidentSubmitted event
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    When the reporter submits the form
    Then the response status code is 201
    And exactly one IncidentSubmitted event was published

  @PRD-017 @backend
  Scenario: 11th submission from the same fake-IP triggers rate-limit response
    Given the public incident submission endpoint is mounted with a fake limiter capped at 10
    And the reporter prepares a valid anonymous payload
    When the reporter submits the form 10 times from IP "192.0.2.1"
    Then all 10 responses have status code 201
    When the reporter submits the form once more from IP "192.0.2.1"
    Then the response status code is 429

  @PRD-017 @backend
  Scenario: Rate-limit counters are scoped per IP
    Given the public incident submission endpoint is mounted with a fake limiter capped at 2
    And the reporter prepares a valid anonymous payload
    When the reporter submits the form 2 times from IP "192.0.2.1"
    And the reporter submits the form once from IP "192.0.2.2"
    Then the last response status code is 201

  @PRD-001 @PRD-003 @PRD-022 @backend
  Scenario: Submission rejected when consent_data_processing is false
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets consent_data_processing to false
    When the reporter submits the form
    Then the response status code is 422

  @PRD-001 @PRD-003 @PRD-022 @backend
  Scenario: Submission rejected when declaration_truthfulness is false
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets declaration_truthfulness to false
    When the reporter submits the form
    Then the response status code is 422

  @PRD-003 @PRD-031 @backend
  Scenario: Submission rejected when subjects_notified is false without reason
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets subjects_notified to false
    And the reporter omits the field "subjects_notification_reason"
    When the reporter submits the form
    Then the response status code is 422

  @PRD-003 @PRD-031 @backend
  Scenario: Submission accepted when subjects_notified is false with reason
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets subjects_notified to false
    And the reporter sets subjects_notification_reason to "Dane byly zaszyfrowane; ryzyko niskie"
    When the reporter submits the form
    Then the response status code is 201

  @PRD-033 @backend
  Scenario: Direct API call with supervisory_authority_notified=true and null date is rejected
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets supervisory_authority_notified to true
    And the reporter omits the field "supervisory_notification_date"
    When the reporter submits the form
    Then the response status code is 422
    And the response detail[0] loc is "body.supervisory_notification_date"
    And the response detail[0] type is "supervisory_date_required"

  @PRD-033 @backend
  Scenario: Direct API call with future supervisory_notification_date is rejected
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets supervisory_authority_notified to true
    And the reporter sets supervisory_notification_date 1 day after today
    When the reporter submits the form
    Then the response status code is 422
    And the response detail[0] loc is "body.supervisory_notification_date"
    And the response detail[0] type is "supervisory_date_future"

  @PRD-003 @PRD-030 @backend
  Scenario: breach_cause OTHER without detail surfaces with loc
    Given the public incident submission endpoint is mounted
    And the reporter prepares a valid anonymous payload
    And the reporter sets breach_cause to "OTHER"
    And the reporter omits the field "breach_cause_detail"
    When the reporter submits the form
    Then the response status code is 422
    And the response detail[0] loc is "body.breach_cause_detail"
    And the response detail[0] type is "breach_cause_detail_required"
