Feature: Admin review of incident reports
  All scenarios verify the admin-review slice end-to-end via the FastAPI
  TestClient. Each route requires a valid admin JWT; the 401 paths cover
  missing, expired, and forged tokens.

  @PRD-008 @backend
  Scenario: Admin receives a paginated list of all incidents without filters
    Given the admin is authenticated with a valid access token
    And 5 incidents exist in the database with various statuses
    When the admin GETs "/api/incidents?limit=20&offset=0"
    Then the response status code is 200
    And the response body field "total" equals 5
    And the response body field "returned" equals 5
    And the response body field "offset" equals 0
    And the response body field "items" has 5 elements

  @PRD-008 @backend
  Scenario: Admin filters incident list by status equal to IN_REVIEW
    Given the admin is authenticated with a valid access token
    And 3 incidents with status "SUBMITTED" and 2 with status "IN_REVIEW" exist
    When the admin GETs "/api/incidents?status=IN_REVIEW&limit=20&offset=0"
    Then the response status code is 200
    And the response body field "total" equals 2
    And every item in the response has "status" equal to "IN_REVIEW"

  @PRD-008 @backend
  Scenario: Admin filters incident list by risk_level equal to HIGH
    Given the admin is authenticated with a valid access token
    And 2 incidents with risk_level "HIGH" and 3 with risk_level "LOW" exist
    When the admin GETs "/api/incidents?risk_level=HIGH&limit=20&offset=0"
    Then the response status code is 200
    And the response body field "total" equals 2
    And every item in the response has "risk_level" equal to "HIGH"

  @PRD-008 @backend
  Scenario: Admin filters incidents by report date range
    Given the admin is authenticated with a valid access token
    And 3 incidents exist on dates "2026-04-15", "2026-05-01", "2026-05-08"
    When the admin GETs "/api/incidents?date_from=2026-05-01&date_to=2026-05-08&limit=20&offset=0"
    Then the response status code is 200
    And the response body field "total" equals 2

  @PRD-008 @backend
  Scenario: Admin applies status and date range filters simultaneously
    Given the admin is authenticated with a valid access token
    And an incident with status "IN_REVIEW" on date "2026-05-05" exists
    And an incident with status "SUBMITTED" on date "2026-05-05" exists
    And an incident with status "IN_REVIEW" on date "2026-04-01" exists
    When the admin GETs "/api/incidents?status=IN_REVIEW&date_from=2026-05-01&date_to=2026-05-31&limit=20&offset=0"
    Then the response status code is 200
    And the response body field "total" equals 1

  @PRD-008 @backend
  Scenario: Admin fetches first page of a large incident list
    Given the admin is authenticated with a valid access token
    And 25 incidents exist in the database
    When the admin GETs "/api/incidents?limit=10&offset=0"
    Then the response status code is 200
    And the response body field "total" equals 25
    And the response body field "returned" equals 10
    And the response body field "items" has 10 elements

  @PRD-008 @backend
  Scenario: Admin fetches the second page of results
    Given the admin is authenticated with a valid access token
    And 25 incidents exist in the database
    When the admin GETs "/api/incidents?limit=10&offset=10"
    Then the response status code is 200
    And the response body field "total" equals 25
    And the response body field "returned" equals 10

  @PRD-008 @backend
  Scenario: Admin fetches the final partial page of results
    Given the admin is authenticated with a valid access token
    And 25 incidents exist in the database
    When the admin GETs "/api/incidents?limit=10&offset=20"
    Then the response status code is 200
    And the response body field "total" equals 25
    And the response body field "returned" equals 5
    And the response body field "items" has 5 elements

  @PRD-007 @PRD-008 @backend
  Scenario: GET /api/incidents without Authorization header returns 401
    Given the admin sends no Authorization header
    When the admin GETs "/api/incidents"
    Then the response status code is 401
    And the response body has "detail" equal to "missing_or_invalid_token"

  @PRD-007 @PRD-008 @backend
  Scenario: GET /api/incidents with an expired JWT returns 401
    Given the admin presents a token that expired one hour ago
    When the admin GETs "/api/incidents"
    Then the response status code is 401
    And the response body has "detail" equal to "token_expired"

  @PRD-007 @PRD-008 @backend
  Scenario: GET /api/incidents with a tampered JWT signature returns 401
    Given the admin presents a token signed with the wrong secret
    When the admin GETs "/api/incidents"
    Then the response status code is 401
    And the response body has "detail" equal to "invalid_token_signature"

  @PRD-009 @PRD-023 @backend
  Scenario: Admin views full incident detail including audit timeline
    Given the admin is authenticated with a valid access token
    And an incident with public_id "AHE-2026-042" exists with two audit events
    When the admin GETs "/api/incidents/AHE-2026-042"
    Then the response status code is 200
    And the response body field "public_id" equals "AHE-2026-042"
    And the response body field "audit_timeline" has 2 elements

  @PRD-009 @backend
  Scenario: GET /api/incidents/{public_id} for non-existent incident returns 404
    Given the admin is authenticated with a valid access token
    When the admin GETs "/api/incidents/AHE-2026-999"
    Then the response status code is 404

  @PRD-010 @PRD-019 @backend
  Scenario: Admin sets incident status to IN_REVIEW and a STATUS_CHANGED audit event is written
    Given the admin is authenticated with a valid access token
    And an incident with public_id "AHE-2026-010" exists with status "SUBMITTED"
    When the admin PATCHes "/api/incidents/AHE-2026-010" with body {"status":"IN_REVIEW"}
    Then the response status code is 200
    And the response body field "status" equals "IN_REVIEW"
    And one audit event of type "STATUS_CHANGED" was appended

  @PRD-011 @PRD-019 @backend
  Scenario: Admin appends an internal note and a NOTE_ADDED audit event is written
    Given the admin is authenticated with a valid access token
    And an incident with public_id "AHE-2026-011" exists
    When the admin PATCHes "/api/incidents/AHE-2026-011" with body {"internal_note":"Confirmed breach. 250 customers affected."}
    Then the response status code is 200
    And one audit event of type "NOTE_ADDED" was appended

  @PRD-033 @PRD-023 @backend
  Scenario: Admin sets supervisory_authority_notified TRUE with a valid date
    Given the admin is authenticated with a valid access token
    And an incident with public_id "AHE-2026-033" exists
    When the admin PATCHes "/api/incidents/AHE-2026-033" with body {"supervisory_authority_notified":true,"supervisory_notification_date":"2026-05-10"}
    Then the response status code is 200
    And the response body field "supervisory_authority_notified" equals true
    And the response body field "supervisory_notification_date" equals "2026-05-10"

  @PRD-033 @backend
  Scenario: PATCH with supervisory_authority_notified TRUE but no date returns 422
    Given the admin is authenticated with a valid access token
    And an incident with public_id "AHE-2026-033" exists
    When the admin PATCHes "/api/incidents/AHE-2026-033" with body {"supervisory_authority_notified":true}
    Then the response status code is 422

  @PRD-020 @PRD-009 @backend
  Scenario: GET /api/incidents/{public_id}/audit returns the ordered timeline
    Given the admin is authenticated with a valid access token
    And an incident with public_id "AHE-2026-020" with three audit events in time order exists
    When the admin GETs "/api/incidents/AHE-2026-020/audit"
    Then the response status code is 200
    And the response body field "items" has 3 elements
    And the items are sorted oldest-first

  @PRD-016 @PRD-020 @backend
  Scenario: Audit timeline shows anonymised IP for entries where reporter_ip has been masked
    Given the admin is authenticated with a valid access token
    And an incident with public_id "AHE-2026-016" exists with an INCIDENT_CREATED event whose actor_ip is null
    When the admin GETs "/api/incidents/AHE-2026-016/audit"
    Then the response status code is 200
    And no item in the response has actor_ip equal to "203.0.113.42"

  @PRD-008 @backend
  Scenario: PATCH body with unexpected fields returns 422 due to extra forbid
    Given the admin is authenticated with a valid access token
    And an incident with public_id "AHE-2026-042" exists
    When the admin PATCHes "/api/incidents/AHE-2026-042" with body {"status":"IN_REVIEW","reporter_email":"hacked@evil.com"}
    Then the response status code is 422

  @PRD-008 @backend
  Scenario: Admin searches incidents by partial reporter email match
    Given the admin is authenticated with a valid access token
    And an incident from "alice@example.com" exists
    And an incident from "bob@other.com" exists
    When the admin GETs "/api/incidents?reporter_email=alice&limit=20&offset=0"
    Then the response status code is 200
    And the response body field "total" equals 1

  @PRD-009 @PRD-010 @backend
  Scenario: GET response carries the row version as an ETag and JSON field
    Given the admin is authenticated with a valid access token
    And an incident with public_id "AHE-2026-042" exists at version 3
    When the admin GETs "/api/incidents/AHE-2026-042"
    Then the response status code is 200
    And the response ETag is for version 3
    And the response body field "version" equals 3

  @PRD-010 @backend
  Scenario: PATCH with matching If-Match succeeds and increments version
    Given the admin is authenticated with a valid access token
    And an incident with public_id "AHE-2026-100" exists at version 3
    When the admin PATCHes "/api/incidents/AHE-2026-100" with body {"status":"IN_REVIEW"} and header If-Match "3"
    Then the response status code is 200
    And the response ETag is for version 4
    And the response body field "version" equals 4

  @PRD-010 @backend
  Scenario: PATCH with stale If-Match returns 409 with diff envelope
    Given the admin is authenticated with a valid access token
    And an incident with public_id "AHE-2026-100" exists at version 2 with status "IN_REVIEW"
    When the admin PATCHes "/api/incidents/AHE-2026-100" with body {"status":"ESCALATED_UODO"} and header If-Match "1"
    Then the response status code is 409
    And the response body field "detail" equals "version_conflict"
    And the response body field "current_version" equals 2

  @PRD-010 @backend
  Scenario: PATCH without If-Match during deprecation window succeeds with Deprecation header
    Given the admin is authenticated with a valid access token
    And an incident with public_id "AHE-2026-100" exists at version 1
    And the enforce_if_match flag is false
    When the admin PATCHes "/api/incidents/AHE-2026-100" with body {"status":"IN_REVIEW"}
    Then the response status code is 200
    And the response header "deprecation" equals "true"

  @PRD-010 @backend
  Scenario: PATCH without If-Match after deprecation window returns 428
    Given the admin is authenticated with a valid access token
    And an incident with public_id "AHE-2026-100" exists at version 1
    And the enforce_if_match flag is true
    When the admin PATCHes "/api/incidents/AHE-2026-100" with body {"status":"IN_REVIEW"}
    Then the response status code is 428
    And the response body field "detail" equals "if_match_required"
