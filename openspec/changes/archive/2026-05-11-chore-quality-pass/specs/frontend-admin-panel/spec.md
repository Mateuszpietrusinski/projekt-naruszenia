## ADDED Requirements

### Requirement: Incident detail GET reads the ETag and the PATCH form sends it back as If-Match

The `useIncident` hook SHALL extract the `ETag` header from the GET response AND expose it via the query data as `version: number`. The `<IncidentPatchForm>` SHALL send `If-Match: "<version>"` on every PATCH request through `apiFetch`. The form SHALL listen for HTTP 409 responses and route them to a conflict-resolution surface (next requirement).

#### Scenario: Form sends the current version as If-Match

- **WHEN** the detail page loads for `AHE-2026-042` and the server returned `ETag: "3"`
- **AND** the admin changes `status` to `IN_REVIEW` and clicks Submit
- **THEN** the outgoing PATCH request carries header `If-Match: "3"`

---

### Requirement: 409 Conflict opens a picker that lets the admin choose server-or-mine per field

When `apiFetch` returns a 409 with `{detail: "version_conflict", current_version, current_state, submitted_state}`, the `<IncidentPatchForm>` SHALL render an inline conflict-resolution surface listing every field present in `submitted_state` with three controls: the current server value, the admin's submitted value, and a radio choice "keep server" / "use mine". On confirm, the form SHALL issue a new PATCH with `If-Match: "<current_version>"` and a body composed of the chosen values. The admin SHALL NOT lose unsaved field edits during the conflict-resolution flow.

#### Scenario: Two admins edit the same incident — second one sees a conflict picker

- **WHEN** admin B's PATCH returns HTTP 409 with `current_version=2`, `current_state={"status":"IN_REVIEW"}`, `submitted_state={"status":"ESCALATED_UODO"}`
- **THEN** the form remains mounted (no navigation)
- **AND** a conflict surface is rendered with the row "status: server=IN_REVIEW · mine=ESCALATED_UODO"
- **AND** the row has two radio buttons "Zachowaj serwerową wartość" / "Użyj mojej"

#### Scenario: Choosing "mine" and re-submitting succeeds against the new version

- **WHEN** the admin selects "Użyj mojej" for the status row and clicks Submit
- **THEN** a new PATCH is sent with `If-Match: "2"` AND body `{"status":"ESCALATED_UODO"}`
- **AND** on HTTP 200 the form closes the conflict surface
- **AND** the detail page re-fetches and reflects the new state

---

### Requirement: Logout latch prevents a concurrent refresh from rewriting the access token

The `apiFetch` module SHALL expose `setLoggingOut(true|false)` and SHALL gate the transparent-refresh path on the latch: while the latch is `true`, a 401 response SHALL NOT trigger a refresh attempt, and any pending refresh SHALL NOT write its result back to `AuthContext`. `useAuth.logout()` SHALL set the latch BEFORE awaiting `logoutRequest()`, then clear `queryClient`, then release the latch. This closes the race where a 401 in flight at logout time could refresh + repopulate the token after `queryClient.clear()`.

#### Scenario: A request in flight during logout cannot resurrect the session

- **WHEN** a `GET /api/incidents?limit=20` is in flight at time T0
- **AND** the admin clicks "Wyloguj" at T0+10ms — `setLoggingOut(true)` is called
- **AND** the GET response arrives at T0+30ms with HTTP 401 `{"detail":"token_expired"}`
- **THEN** `apiFetch` does NOT issue `POST /api/auth/refresh`
- **AND** the inflight request resolves to `{ok:false, error:{kind:"unauthorized"}}`
- **AND** AuthContext.accessToken is null
- **AND** the browser navigates to `/admin/login`

#### Scenario: Latch is released after logout completes so login can issue a fresh token

- **WHEN** `useAuth.logout()` finishes (the `/api/auth/logout` POST resolved AND `queryClient.clear()` ran)
- **THEN** `setLoggingOut(false)` is called
- **AND** a subsequent successful `login(...)` writes a new access token to AuthContext without the latch interfering
