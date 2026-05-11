---
side: backend
change: slice-incident-intake
description: >
  BDD scenarios for the public breach-report submission endpoint.
  All scenarios translate 1:1 to pytest-bdd .feature files under
  backend/tests/bdd/features/incident_intake.feature.
  Tags: @PRD-### + @backend. Every scenario is executable via
  `uv run pytest -m bdd`.
---

# Scenarios: Incident Intake (POST /api/incidents)

## Happy path

### Scenario 01 — Anonymous reporter submits a valid complete form

@PRD-001 @PRD-002 @PRD-003 @PRD-005 @backend

```gherkin
Scenario: Anonymous reporter submits a valid complete breach report
  Given the public incident submission endpoint is available at POST /api/incidents
  And no authentication header is present in the request
  And the reporter sets "reporter_anonymous" to true
  And the reporter provides all required fields for sections C, D, E, F, G, H, J
  And "reporter_first_name", "reporter_last_name", and "reporter_email" are absent from the payload
  When the reporter submits the form
  Then the response status code is 201
  And the response body contains a field "public_id" matching the pattern "AHE-\d{4}-\d{3}"
  And the response body contains "status" equal to "SUBMITTED"
  And the database row for the new incident has "reporter_first_name" as NULL
  And the database row has "reporter_last_name" as NULL
  And the database row has "reporter_email" as NULL
```

### Scenario 02 — Identified reporter submits a valid complete form

@PRD-001 @PRD-002 @PRD-003 @PRD-005 @backend

```gherkin
Scenario: Identified reporter submits a valid complete breach report
  Given the public incident submission endpoint is available at POST /api/incidents
  And the reporter sets "reporter_anonymous" to false
  And the reporter provides "reporter_first_name" equal to "Anna"
  And the reporter provides "reporter_last_name" equal to "Kowalska"
  And the reporter provides "reporter_email" equal to "anna.kowalska@example.com"
  And the reporter provides "reporter_role" equal to "EMPLOYEE"
  And the reporter provides all other required fields for sections C, D, E, F, G, H, J
  When the reporter submits the form
  Then the response status code is 201
  And the response body contains a field "public_id" matching the pattern "AHE-\d{4}-\d{3}"
  And the database row for the new incident has "reporter_email" equal to "anna.kowalska@example.com"
  And the database row has "reporter_anonymous" equal to false
```

### Scenario 03 — PRELIMINARY report type is accepted with reduced narrative fields

@PRD-003 @PRD-004 @backend

```gherkin
Scenario: Reporter submits a preliminary breach report when 72-hour deadline is at risk
  Given the reporter sets "report_type" to "PRELIMINARY"
  And the reporter provides all strictly required fields
  And "remediation_measures" is absent from the payload
  And "communication_with_subjects" is absent from the payload
  When the reporter submits the form
  Then the response status code is 201
  And the response body contains "status" equal to "SUBMITTED"
```

---

## Validation failures

### Scenario 04 — Missing required field: breach_type

@PRD-001 @PRD-003 @backend

```gherkin
Scenario: Submission is rejected when breach_type is absent
  Given the reporter provides an otherwise valid payload
  And "breach_type" is absent from the payload
  When the reporter submits the form
  Then the response status code is 422
  And the response body contains an error for field "breach_type"
  And the error message indicates the field is required
```

### Scenario 05 — Invalid value for affected_persons_count_estimate (negative integer)

@PRD-003 @backend

```gherkin
Scenario: Submission is rejected when affected_persons_count_estimate is a negative number
  Given the reporter provides an otherwise valid payload
  And "affected_persons_count_estimate" is set to "-1"
  When the reporter submits the form
  Then the response status code is 422
  And the response body contains an error for field "affected_persons_count_estimate"
  And the error message indicates the value must be a non-negative integer or "nieznana"
```

### Scenario 06 — Invalid value for affected_persons_count_estimate (non-numeric string)

@PRD-003 @backend

```gherkin
Scenario: Submission is rejected when affected_persons_count_estimate is an arbitrary string
  Given the reporter provides an otherwise valid payload
  And "affected_persons_count_estimate" is set to "dużo"
  When the reporter submits the form
  Then the response status code is 422
  And the response body contains an error for field "affected_persons_count_estimate"
```

---

## Conditional logic — breach cause

### Scenario 07 — breach_cause = OTHER requires breach_cause_detail

@PRD-003 @PRD-030 @backend

```gherkin
Scenario: Submission is rejected when breach_cause is OTHER but breach_cause_detail is missing
  Given the reporter sets "breach_cause" to "OTHER"
  And "breach_cause_detail" is absent from the payload
  And all other required fields are valid
  When the reporter submits the form
  Then the response status code is 422
  And the response body contains an error referencing "breach_cause_detail"
  And the error message states that breach_cause_detail is required when breach_cause is OTHER
```

### Scenario 08 — breach_cause = OTHER with breach_cause_detail is accepted

@PRD-003 @PRD-030 @backend

```gherkin
Scenario: Submission succeeds when breach_cause is OTHER and breach_cause_detail is provided
  Given the reporter sets "breach_cause" to "OTHER"
  And the reporter sets "breach_cause_detail" to "Nieprzewidziana awaria dostawcy usług chmurowych"
  And all other required fields are valid
  When the reporter submits the form
  Then the response status code is 201
```

---

## Conditional logic — anonymous mode

### Scenario 09 — Anonymous mode rejects reporter_email in payload

@PRD-002 @PRD-032 @backend

```gherkin
Scenario: Anonymous submission is rejected when reporter_email is provided
  Given the reporter sets "reporter_anonymous" to true
  And the reporter provides "reporter_email" equal to "anon@example.com"
  And all other required fields are valid
  When the reporter submits the form
  Then the response status code is 422
  And the response body contains an error stating that identified fields must be absent in anonymous mode
```

### Scenario 10 — Identified mode requires first name, last name, email, and role

@PRD-002 @PRD-032 @backend

```gherkin
Scenario: Identified submission is rejected when reporter_email is missing
  Given the reporter sets "reporter_anonymous" to false
  And the reporter provides "reporter_first_name" equal to "Jan"
  And the reporter provides "reporter_last_name" equal to "Nowak"
  And "reporter_email" is absent from the payload
  And "reporter_role" is set to "EMPLOYEE"
  And all other required fields are valid
  When the reporter submits the form
  Then the response status code is 422
  And the response body contains an error for "reporter_email"
```

---

## Conditional logic — 72-hour delay

### Scenario 11 — Late submission without delay reason is rejected

@PRD-003 @PRD-029 @backend

```gherkin
Scenario: Submission more than 72 hours after detection is rejected without delay reason
  Given the reporter sets "incident_detected_date" to 5 days before today
  And "notification_delay_reason" is absent from the payload
  And all other required fields are valid
  When the reporter submits the form
  Then the response status code is 422
  And the response body contains an error for "notification_delay_reason"
  And the error message states that a reason is required for submissions more than 72 hours after detection
```

### Scenario 12 — Late submission with delay reason is accepted

@PRD-003 @PRD-029 @backend

```gherkin
Scenario: Submission more than 72 hours after detection is accepted with delay reason
  Given the reporter sets "incident_detected_date" to 5 days before today
  And the reporter sets "notification_delay_reason" to "Trwało dochodzenie wewnętrzne wymagające ustalenia zakresu naruszenia przed powiadomieniem"
  And all other required fields are valid
  When the reporter submits the form
  Then the response status code is 201
```

---

## ENISA risk scoring

### Scenario 13 — HEALTH data + over 1000 persons yields HIGH risk level

@PRD-013 @backend

```gherkin
Scenario: System computes HIGH risk when health data and large subject count are present
  Given the reporter includes "HEALTH" in "affected_data_categories"
  And the reporter sets "affected_persons_count_estimate" to "1500"
  And the reporter sets "malicious_intent" to false
  And the reporter sets "data_encrypted" to false
  And the reporter sets "data_pseudonymised" to false
  And the reporter sets "children_involved" to false
  And the reporter sets "special_categories_art9" to true
  And all other required fields are valid
  When the reporter submits the form
  Then the response status code is 201
  And the response body contains "computed_risk_level" equal to "HIGH" or "VERY_HIGH"
  And the database row stores "risk_level" equal to "HIGH" or "VERY_HIGH"
```

### Scenario 14 — Low-sensitivity data with no malice yields LOW risk level

@PRD-013 @backend

```gherkin
Scenario: System computes LOW risk when only contact data is affected with few subjects
  Given the reporter includes only "CONTACT" in "affected_data_categories"
  And the reporter sets "affected_persons_count_estimate" to "5"
  And the reporter sets "malicious_intent" to false
  And the reporter sets "data_encrypted" to true
  And the reporter sets "data_pseudonymised" to false
  And the reporter sets "children_involved" to false
  And the reporter sets "special_categories_art9" to false
  And all other required fields are valid
  When the reporter submits the form
  Then the response status code is 201
  And the response body contains "computed_risk_level" equal to "LOW"
```

---

## Public ID format and sequencing

### Scenario 15 — Returned public_id matches the AHE-YYYY-NNN pattern

@PRD-005 @backend

```gherkin
Scenario: The public_id in the 201 response conforms to the AHE-YYYY-NNN format
  Given the reporter provides a valid payload
  When the reporter submits the form
  Then the response status code is 201
  And the response body field "public_id" matches the regular expression "^AHE-\d{4}-\d{3}$"
  And the year segment of "public_id" equals the current calendar year
```

### Scenario 16 — Two consecutive reports in the same year get incrementing sequence numbers

@PRD-005 @backend

```gherkin
Scenario: Sequence number increments for each report within the same year
  Given no incident reports exist for the current year
  When the first reporter submits a valid form
  Then the response body field "public_id" ends with "-001"
  When the second reporter submits a valid form
  Then the response body field "public_id" ends with "-002"
```

---

## Audit log

### Scenario 17 — Successful submission writes exactly one INCIDENT_CREATED audit event

@PRD-003 @backend

```gherkin
Scenario: A successful submission causes exactly one INCIDENT_CREATED audit event
  Given the reporter provides a valid payload
  When the reporter submits the form
  Then the response status code is 201
  And exactly one audit_event record exists in the audit store with type "INCIDENT_CREATED"
  And the audit_event references the public_id from the response
  And the audit_event is immutable (no update or delete endpoint exists for it)
```

---

## Rate limiting

### Scenario 18 — 11th submission from the same IP within 60 seconds is rejected

@PRD-017 @backend

```gherkin
Scenario: Rate limit is enforced at 10 requests per minute per IP
  Given 10 valid submissions have already been made from IP address "192.0.2.1" within the last 60 seconds
  When an 11th submission is made from the same IP "192.0.2.1"
  Then the response status code is 429
  And the response headers contain "Retry-After" with a value greater than 0
  And the response body explains that the rate limit has been exceeded
```

### Scenario 19 — Different IP is not affected by another IP's rate limit

@PRD-017 @backend

```gherkin
Scenario: Rate limit counters are scoped per IP address
  Given 10 valid submissions have already been made from IP address "192.0.2.1" within the last 60 seconds
  When a submission is made from a different IP address "192.0.2.2"
  Then the response status code is 201
```

---

## Section J — consent gate

### Scenario 20 — Submission without consent_data_processing is rejected

@PRD-001 @PRD-003 @PRD-022 @backend

```gherkin
Scenario: Submission is blocked when the data-processing consent checkbox is false
  Given the reporter provides an otherwise valid payload
  And the reporter sets "consent_data_processing" to false
  When the reporter submits the form
  Then the response status code is 422
  And the response body contains an error for "consent_data_processing"
  And the error message states that consent is required to process the submission
```

### Scenario 21 — Submission without declaration_truthfulness is rejected

@PRD-001 @PRD-003 @PRD-022 @backend

```gherkin
Scenario: Submission is blocked when the truthfulness declaration is false
  Given the reporter provides an otherwise valid payload
  And the reporter sets "declaration_truthfulness" to false
  When the reporter submits the form
  Then the response status code is 422
  And the response body contains an error for "declaration_truthfulness"
```

---

## Subjects notification conditional

### Scenario 22 — subjects_notified = false requires notification reason

@PRD-003 @PRD-031 @backend

```gherkin
Scenario: Submission is rejected when subjects_notified is false but no reason is given
  Given the reporter sets "subjects_notified" to false
  And "subjects_notification_reason" is absent from the payload
  And all other required fields are valid
  When the reporter submits the form
  Then the response status code is 422
  And the response body contains an error for "subjects_notification_reason"
```

### Scenario 23 — subjects_notified = false with reason is accepted

@PRD-003 @PRD-031 @backend

```gherkin
Scenario: Submission succeeds when subjects_notified is false and a reason is provided
  Given the reporter sets "subjects_notified" to false
  And the reporter sets "subjects_notification_reason" to "Dane były zaszyfrowane; ryzyko dla osób jest niskie"
  And all other required fields are valid
  When the reporter submits the form
  Then the response status code is 201
```

---

<!-- chore-quality-pass (2026-05-11) -->

### Requirement: Backend rejects supervisory_authority_notified TRUE without a valid date (PRD-033 server enforcement)

The intake use case SHALL raise an `IncidentValidationError` whenever the submitted body has `supervisory_authority_notified=TRUE` AND (`supervisory_notification_date` is null OR `supervisory_notification_date > today`). The error SHALL surface as HTTP 422 with `loc=("body", "supervisory_notification_date")`. This mirrors the frontend Zod check that already enforces the rule, removing the silent-divergence path where a direct API caller can persist contradictory state.

#### Scenario: Direct API call with supervisory_authority_notified=true and null date is rejected

- **WHEN** a `POST /api/incidents` body has `supervisory_authority_notified=true` AND `supervisory_notification_date=null`
- **THEN** the backend responds HTTP 422
- **AND** the response body is `{"detail":[{"loc":["body","supervisory_notification_date"],"msg":"<polish>","type":"supervisory_date_required"}]}`
- **AND** no `incident` row is inserted
- **AND** no `audit_event` row is inserted

#### Scenario: Direct API call with future supervisory_notification_date is rejected

- **WHEN** the body has `supervisory_authority_notified=true` AND `supervisory_notification_date=<tomorrow>`
- **THEN** the backend responds HTTP 422 with the same `loc=("body","supervisory_notification_date")` envelope
- **AND** the error `type` is `"supervisory_date_future"`

---

### Requirement: Backend enforces DPO-vs-controller contact mutual exclusion (PRD-034 server enforcement)

The intake use case SHALL raise an `IncidentValidationError` whenever the submitted body has `org_has_dpo=TRUE` AND `dpo_name` or `dpo_email` is missing, OR `org_has_dpo=FALSE` AND `controller_contact_name` or `controller_contact_email` is missing. The error surfaces as HTTP 422 with `loc` pointing at the first missing field. This mirrors the frontend Zod rule.

#### Scenario: org_has_dpo true without DPO contacts is rejected

- **WHEN** a `POST /api/incidents` body has `org_has_dpo=true` AND `dpo_email=null`
- **THEN** the backend responds HTTP 422 with `loc=["body","dpo_email"]`
- **AND** the error `type` is `"dpo_contact_required"`

#### Scenario: org_has_dpo false without controller contacts is rejected

- **WHEN** a `POST /api/incidents` body has `org_has_dpo=false` AND `controller_contact_email=null`
- **THEN** the backend responds HTTP 422 with `loc=["body","controller_contact_email"]`
- **AND** the error `type` is `"controller_contact_required"`

#### Scenario: Body that satisfies the mutual exclusion is accepted

- **WHEN** a `POST /api/incidents` body has `org_has_dpo=true` with non-empty `dpo_name`+`dpo_email`, and `controller_contact_name=null`+`controller_contact_email=null`
- **THEN** the backend responds HTTP 201
- **AND** an `incident` row is inserted with the DPO fields populated
- **AND** controller-contact columns remain null

---

### Requirement: HTTP 422 envelope for business-rule errors uses FastAPI-shaped detail array

When a domain `IncidentValidationError` reaches the HTTP layer, the response body SHALL be `{"detail":[{"loc":[...], "msg":"<polish-text>", "type":"<machine-code>"}]}`. The previous `{"detail":"<plain-string>"}` shape SHALL NOT appear on any 422 response. The frontend `parseValidationError` is the consumer of record; this requirement closes the silent-divergence where business-rule errors landed in `generalErrors` instead of routing to the offending field.

#### Scenario: Late-submission delay-reason missing surfaces with loc

- **WHEN** a `POST /api/incidents` body has `incident_detected_date` ≥ 4 days ago AND `notification_delay_reason=""`
- **THEN** the backend responds HTTP 422
- **AND** `body.detail` is an array of length 1
- **AND** `body.detail[0].loc == ["body","notification_delay_reason"]`
- **AND** `body.detail[0].type == "notification_delay_required"`

#### Scenario: breach_cause OTHER without detail surfaces with loc

- **WHEN** the body has `breach_cause="OTHER"` AND `breach_cause_detail=null`
- **THEN** the response body matches the FastAPI envelope with `loc=["body","breach_cause_detail"]` AND `type="breach_cause_detail_required"`

#### Scenario: Multiple violations surface as multiple detail entries

- **WHEN** the body violates two rules simultaneously (e.g. anonymous reporter PLUS empty consent)
- **THEN** `body.detail` is an array with one entry per violation
- **AND** each entry has its own `loc` AND `type`
