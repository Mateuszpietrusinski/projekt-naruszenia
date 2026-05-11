## ADDED Requirements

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
