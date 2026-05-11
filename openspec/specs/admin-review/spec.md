---
side: backend
covers:
  - PRD-008
  - PRD-009
  - PRD-010
  - PRD-011
  - PRD-012
  - PRD-020
  - PRD-023
  - PRD-033
---

# Scenarios: Admin Review (GET+PATCH /api/incidents)

All scenarios translate 1:1 to `pytest-bdd` `.feature` file at
`backend/tests/bdd/features/admin_review.feature` + steps at
`backend/tests/bdd/steps/admin_review_steps.py`.

Every `@when` step that calls application code wraps an `async def`
via `asyncio.run(...)` in the synchronous step definition body,
consistent with the project's `pytest-bdd` convention.

---

## Scenario 01 — Admin lists all incidents with no filter (happy path)

```gherkin
@PRD-008 @backend
Scenario: Admin receives a paginated list of all incidents without filters
  Given the admin is authenticated with a valid access token
  And 5 incidents exist in the database with various statuses
  When GET /api/incidents?limit=20&offset=0
  Then the response status code is 200
  And the response body contains a field "total" equal to 5
  And the response body contains a field "returned" equal to 5
  And the response body contains a field "offset" equal to 0
  And the response body contains a field "items" with 5 elements
  And each element includes "public_id", "status", "risk_level", "report_date", "org_name"
```

---

## Scenario 02 — Admin filters incidents by status

```gherkin
@PRD-008 @backend
Scenario: Admin filters incident list by status=IN_REVIEW
  Given the admin is authenticated with a valid access token
  And 3 incidents with status "SUBMITTED" and 2 with status "IN_REVIEW" exist
  When GET /api/incidents?status=IN_REVIEW&limit=20&offset=0
  Then the response status code is 200
  And the response body contains a field "total" equal to 2
  And every item in "items" has "status" equal to "IN_REVIEW"
```

---

## Scenario 03 — Admin filters incidents by risk_level (severity)

```gherkin
@PRD-008 @backend
Scenario: Admin filters incident list by risk_level=HIGH
  Given the admin is authenticated with a valid access token
  And 2 incidents with risk_level "HIGH" and 3 with risk_level "LOW" exist
  When GET /api/incidents?risk_level=HIGH&limit=20&offset=0
  Then the response status code is 200
  And the response body contains a field "total" equal to 2
  And every item in "items" has "risk_level" equal to "HIGH"
```

---

## Scenario 04 — Admin filters incidents by date range

```gherkin
@PRD-008 @backend
Scenario: Admin filters incidents by report date range
  Given the admin is authenticated with a valid access token
  And an incident with report_date "2026-05-01" exists
  And an incident with report_date "2026-05-08" exists
  And an incident with report_date "2026-04-15" exists
  When GET /api/incidents?date_from=2026-05-01&date_to=2026-05-08&limit=20&offset=0
  Then the response status code is 200
  And the response body contains a field "total" equal to 2
  And no item in "items" has report_date before "2026-05-01"
  And no item in "items" has report_date after "2026-05-08"
```

---

## Scenario 05 — Admin applies combined filters

```gherkin
@PRD-008 @backend
Scenario: Admin applies status and date range filters simultaneously
  Given the admin is authenticated with a valid access token
  And 1 incident with status "IN_REVIEW" and report_date "2026-05-05" exists
  And 1 incident with status "SUBMITTED" and report_date "2026-05-05" exists
  And 1 incident with status "IN_REVIEW" and report_date "2026-04-01" exists
  When GET /api/incidents?status=IN_REVIEW&date_from=2026-05-01&date_to=2026-05-31&limit=20&offset=0
  Then the response status code is 200
  And the response body contains a field "total" equal to 1
  And the single item in "items" has "status" equal to "IN_REVIEW"
```

---

## Scenario 06 — Admin paginates to first page

```gherkin
@PRD-008 @backend
Scenario: Admin fetches first page of a large incident list
  Given the admin is authenticated with a valid access token
  And 25 incidents exist in the database
  When GET /api/incidents?limit=10&offset=0
  Then the response status code is 200
  And the response body contains a field "total" equal to 25
  And the response body contains a field "returned" equal to 10
  And the response body contains a field "offset" equal to 0
  And the field "items" contains exactly 10 elements
```

---

## Scenario 07 — Admin paginates to second page

```gherkin
@PRD-008 @backend
Scenario: Admin fetches the second page of results
  Given the admin is authenticated with a valid access token
  And 25 incidents exist in the database
  When GET /api/incidents?limit=10&offset=10
  Then the response status code is 200
  And the response body contains a field "total" equal to 25
  And the response body contains a field "returned" equal to 10
  And the response body contains a field "offset" equal to 10
```

---

## Scenario 08 — Admin paginates to last (partial) page

```gherkin
@PRD-008 @backend
Scenario: Admin fetches the final partial page of results
  Given the admin is authenticated with a valid access token
  And 25 incidents exist in the database
  When GET /api/incidents?limit=10&offset=20
  Then the response status code is 200
  And the response body contains a field "total" equal to 25
  And the response body contains a field "returned" equal to 5
  And the field "items" contains exactly 5 elements
```

---

## Scenario 09 — List requires JWT: missing Authorization header returns 401

```gherkin
@PRD-007 @PRD-008 @backend
Scenario: GET /api/incidents without Authorization header returns 401
  Given no Authorization header is present in the request
  When GET /api/incidents
  Then the response status code is 401
  And the response body contains "detail" with value "missing_or_invalid_token"
  And the response body does NOT contain any incident data
```

---

## Scenario 10 — List requires JWT: expired token returns 401

```gherkin
@PRD-007 @PRD-008 @backend
Scenario: GET /api/incidents with an expired JWT returns 401
  Given an access token that expired 1 hour ago
  When GET /api/incidents with Authorization: Bearer <expired_token>
  Then the response status code is 401
  And the response body contains "detail" with value "token_expired"
```

---

## Scenario 11 — List requires JWT: bad signature returns 401

```gherkin
@PRD-007 @PRD-008 @backend
Scenario: GET /api/incidents with a tampered JWT signature returns 401
  Given a JWT with a forged signature (signed with a wrong secret)
  When GET /api/incidents with Authorization: Bearer <forged_token>
  Then the response status code is 401
  And the response body contains "detail" with value "invalid_token_signature"
```

---

## Scenario 12 — Admin views full incident detail (happy path)

```gherkin
@PRD-009 @PRD-023 @backend
Scenario: Admin views full incident detail including audit timeline
  Given the admin is authenticated with a valid access token
  And an incident with public_id "AHE-2026-042" exists with all form sections filled
  And 2 audit_events exist for the incident: INCIDENT_CREATED and STATUS_CHANGED
  When GET /api/incidents/AHE-2026-042
  Then the response status code is 200
  And the response body contains field "public_id" equal to "AHE-2026-042"
  And the response body contains all section fields: "org_name", "breach_type", "risk_level", "remediation_measures", "supervisory_authority_notified"
  And the response body contains field "audit_timeline" with 2 entries
  And the first "audit_timeline" entry has "event_type" equal to "INCIDENT_CREATED"
  And the second "audit_timeline" entry has "event_type" equal to "STATUS_CHANGED"
  And "audit_timeline" entries are sorted oldest-first by "created_at"
  And the response body contains field "notes" as an array
```

---

## Scenario 13 — Admin views detail for unknown public_id returns 404

```gherkin
@PRD-009 @backend
Scenario: GET /api/incidents/{public_id} for non-existent incident returns 404
  Given the admin is authenticated with a valid access token
  And no incident with public_id "AHE-2026-999" exists
  When GET /api/incidents/AHE-2026-999
  Then the response status code is 404
  And the response body contains "detail" identifying the resource as not found
```

---

## Scenario 14 — Admin changes incident status

```gherkin
@PRD-010 @PRD-019 @backend
Scenario: Admin sets incident status to UNDER_REVIEW and a STATUS_CHANGED audit event is written
  Given the admin is authenticated with a valid access token
  And an incident with public_id "AHE-2026-010" exists with status "SUBMITTED"
  When PATCH /api/incidents/AHE-2026-010 with body {"status": "IN_REVIEW"}
  Then the response status code is 200
  And the response body contains field "status" equal to "IN_REVIEW"
  And exactly one new audit_event of type "STATUS_CHANGED" is written
  And the audit_event payload contains "old_status" equal to "SUBMITTED"
  And the audit_event payload contains "new_status" equal to "IN_REVIEW"
  And the audit_event contains "actor_id" matching the authenticated admin's UUID
```

---

## Scenario 15 — Admin adds internal note via PATCH

```gherkin
@PRD-011 @PRD-019 @backend
Scenario: Admin appends an internal note and a NOTE_ADDED audit event is written
  Given the admin is authenticated with a valid access token
  And an incident with public_id "AHE-2026-011" exists
  When PATCH /api/incidents/AHE-2026-011 with body {"internal_note": "Confirmed breach. 250 customers affected."}
  Then the response status code is 200
  And the response body field "notes" contains the string "Confirmed breach. 250 customers affected."
  And exactly one new audit_event of type "NOTE_ADDED" is written
  And the audit_event payload contains the note text
  And the note does NOT appear in any reporter-facing response schema
```

---

## Scenario 16 — Admin sets supervisory_notification_date when notified=TRUE

```gherkin
@PRD-033 @PRD-023 @backend
Scenario: Admin sets supervisory_authority_notified=TRUE with a valid date
  Given the admin is authenticated with a valid access token
  And an incident with public_id "AHE-2026-033" exists
  And today's date is "2026-05-10"
  When PATCH /api/incidents/AHE-2026-033 with body {"supervisory_authority_notified": true, "supervisory_notification_date": "2026-05-10"}
  Then the response status code is 200
  And the response body field "supervisory_authority_notified" is true
  And the response body field "supervisory_notification_date" equals "2026-05-10"
  And exactly one new audit_event of type "STATUS_CHANGED" or "SUPERVISORY_DATE_SET" is written
```

---

## Scenario 17 — Admin escalates without supervisory_notification_date returns 422

```gherkin
@PRD-033 @backend
Scenario: PATCH with supervisory_authority_notified=TRUE but no date returns 422
  Given the admin is authenticated with a valid access token
  And an incident with public_id "AHE-2026-033" exists
  When PATCH /api/incidents/AHE-2026-033 with body {"supervisory_authority_notified": true}
  Then the response status code is 422
  And the response body error locates "supervisory_notification_date" as the failing field
  And the error message states the date is required when supervisory_authority_notified is TRUE
  And the incident status in the database is NOT changed
```

---

## Scenario 18 — Admin reads audit timeline as read-only endpoint

```gherkin
@PRD-020 @PRD-009 @backend
Scenario: GET /api/incidents/{public_id}/audit returns the ordered timeline
  Given the admin is authenticated with a valid access token
  And an incident with public_id "AHE-2026-020" exists
  And 3 audit_events exist: INCIDENT_CREATED at T1, STATUS_CHANGED at T2, NOTE_ADDED at T3
  When GET /api/incidents/AHE-2026-020/audit
  Then the response status code is 200
  And the response body is an array with 3 elements
  And elements are ordered oldest-first (T1, T2, T3)
  And each element contains: "event_id", "event_type", "actor_id", "created_at", "payload"
  And no PATCH, PUT, or DELETE endpoint exists for audit_event resources (HTTP 404 or 405)
```

---

## Scenario 19 — Audit timeline respects IP anonymisation display

```gherkin
@PRD-016 @PRD-020 @backend
Scenario: Audit timeline shows anonymised IP for entries where reporter_ip has been masked
  Given the admin is authenticated with a valid access token
  And an incident with public_id "AHE-2026-016" was created more than 72 hours ago
  And the scheduled anonymisation job has already run and set reporter_ip to "203.0.113.0/24"
  When GET /api/incidents/AHE-2026-016/audit
  Then the response status code is 200
  And the INCIDENT_CREATED audit_event entry shows "actor_ip" as "203.0.113.0/24" or null
  And no original IP "203.0.113.42" appears in any field of the response
```

---

## Scenario 20 — PATCH with extra fields is rejected (mass-assignment guard)

```gherkin
@PRD-008 @backend
Scenario: PATCH body with unexpected fields returns 422 due to extra="forbid"
  Given the admin is authenticated with a valid access token
  And an incident with public_id "AHE-2026-042" exists
  When PATCH /api/incidents/AHE-2026-042 with body {"status": "IN_REVIEW", "reporter_email": "hacked@evil.com"}
  Then the response status code is 422
  And the response body error locates "reporter_email" as a forbidden field
  And the incident's reporter_email in the database is NOT changed
```

---

## Scenario 21 — Admin searches incidents by reporter email (partial match)

```gherkin
@PRD-008 @backend
Scenario: Admin searches incidents by partial reporter email match
  Given the admin is authenticated with a valid access token
  And an incident from "alice@example.com" exists
  And an incident from "bob@other.com" exists
  When GET /api/incidents?reporter_email=alice&limit=20&offset=0
  Then the response status code is 200
  And the response body contains a field "total" equal to 1
  And the single item in "items" has "reporter_email" equal to "alice@example.com"
```

---

<!-- chore-quality-pass (2026-05-11) -->

### Requirement: Incident detail GET surfaces a version ETag and PATCH requires If-Match

`GET /api/incidents/{public_id}` SHALL return an `ETag: "<integer>"` header whose value is the row's current `version`. `PATCH /api/incidents/{public_id}` SHALL parse the `If-Match` header and treat it as the expected `version`. The UPDATE SQL SHALL be of the form `UPDATE incident SET ..., version = version + 1 WHERE id = :id AND version = :expected`. On 0 rows updated, the PATCH SHALL respond HTTP 409 Conflict. During the one-release deprecation window, missing `If-Match` is accepted and the response includes a `Deprecation: true` header; after the window, missing `If-Match` returns HTTP 428 Precondition Required.

#### Scenario: GET response includes the row version as ETag

- **WHEN** the admin issues `GET /api/incidents/AHE-2026-042`
- **AND** the database row currently has `version=3`
- **THEN** the response status is 200
- **AND** the response carries `ETag: "3"`
- **AND** the JSON body includes `"version": 3` for client convenience

#### Scenario: PATCH with matching If-Match succeeds and increments version

- **WHEN** the admin issues `PATCH /api/incidents/AHE-2026-042` with header `If-Match: "3"` and body `{"status":"IN_REVIEW"}`
- **AND** the database row's current `version` is 3
- **THEN** the response status is 200
- **AND** the response carries `ETag: "4"`
- **AND** the row's `version` is now 4
- **AND** exactly one `audit_event` row of type `STATUS_CHANGED` was written

---

### Requirement: PATCH on stale version returns HTTP 409 with a diff envelope

When `If-Match` does not match the current `version`, the response SHALL be HTTP 409 with body `{"detail":"version_conflict","current_version":<int>,"current_state":{<server-state of fields the client tried to change>},"submitted_state":{<exactly the same fields with the client's values>}}`. The envelope SHALL include ONLY the fields the client submitted (per design.md OQ1: only-differs). The `audit_event` table SHALL NOT receive a row for the rejected PATCH.

#### Scenario: Two admins patching the same incident — second one gets 409

- **WHEN** admin A and admin B both `GET /api/incidents/AHE-2026-100` simultaneously, both receiving `ETag: "1"`
- **AND** admin A PATCHes with `If-Match: "1"` and `{"status":"IN_REVIEW"}` — succeeds, row is now `version=2`
- **AND** admin B subsequently PATCHes with `If-Match: "1"` and `{"status":"ESCALATED_UODO"}`
- **THEN** admin B's response is HTTP 409
- **AND** `body.detail == "version_conflict"`
- **AND** `body.current_version == 2`
- **AND** `body.current_state == {"status": "IN_REVIEW"}`
- **AND** `body.submitted_state == {"status": "ESCALATED_UODO"}`
- **AND** the row remains at `version=2` with `status=IN_REVIEW`

#### Scenario: Missing If-Match in the deprecation window is accepted with Deprecation header

- **WHEN** the admin issues `PATCH /api/incidents/AHE-2026-100` without `If-Match`
- **AND** the deprecation window is open (controlled by config flag `ENFORCE_IF_MATCH=false`)
- **THEN** the PATCH proceeds (server reads the current version, compares against itself — equivalent to unconditional update)
- **AND** the response carries `Deprecation: true`
- **AND** the response status is 200 or 422 (whatever the underlying validation would produce)

#### Scenario: Missing If-Match after deprecation window is rejected

- **WHEN** `ENFORCE_IF_MATCH=true`
- **AND** the admin issues `PATCH /api/incidents/AHE-2026-100` without `If-Match`
- **THEN** the response status is HTTP 428 Precondition Required
- **AND** the response body is `{"detail":"if_match_required"}`
- **AND** no row mutation occurs
