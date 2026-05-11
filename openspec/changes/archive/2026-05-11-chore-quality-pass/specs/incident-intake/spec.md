## ADDED Requirements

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
