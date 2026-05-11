---
side: frontend
covers:
  - PRD-007
  - PRD-008
  - PRD-009
  - PRD-010
  - PRD-011
  - PRD-012
  - PRD-013
  - PRD-014
  - PRD-015
  - PRD-019
  - PRD-026
  - PRD-027
  - PRD-033
---

# Capability: frontend-admin-panel

## Purpose

DPO-facing admin console implemented as three sibling features under `frontend/src/features/`: `admin-auth/` (login, logout, token lifecycle, route guard), `admin-dashboard/` (paginated filterable incident list + CSV register export), and `admin-incident-detail/` (full incident view with PATCH form, audit timeline, attachment manager, and UODO-draft PDF export). The features never import each other — cross-feature wiring lives in `AppRoutes.tsx` and the `shared/{api,ui,types}/` primitives. Consumes the backend contracts published by `auth`, `admin-review`, `attachments`, `audit-log`, and `export`. Honours PRD-027 with a hard invariant: the refresh token is never reachable from JavaScript; the access token lives only in `AuthContext` in memory.

## Requirements

### Requirement: Admin login form authenticates against `slice-auth`

The `/admin/login` page SHALL render a Polish-labelled email + password
form (React Hook Form + Zod). On submit it SHALL POST to
`/api/auth/login` with `credentials: "include"`. On HTTP 200 it SHALL
store the returned `access_token` in the in-memory `AuthContext` and
navigate to the saved `from` location or `/admin`. On HTTP 401 it SHALL
render the localised "invalid_credentials" message inline. On HTTP 429
it SHALL render the rate-limit message and disable the submit button
for the `Retry-After` duration.

#### Scenario: Successful login redirects to dashboard

```gherkin
@PRD-007 @PRD-026 @PRD-027 @frontend
Scenario: Admin logs in and lands on the dashboard
  Given the admin opens "/admin/login"
  And valid credentials "dpo@example.com" / "Sup3rS3cret!" are registered with slice-auth
  When the admin fills the email and password fields
  And the admin clicks "Zaloguj"
  Then the POST /api/auth/login request is sent with credentials: "include"
  And the response is HTTP 200 with a JSON access_token
  And the access_token is stored in AuthContext in memory only
  And localStorage.length equals 0
  And document.cookie does NOT contain "refresh_token" (HttpOnly is honoured)
  And the browser is at "/admin"
```

#### Scenario: Wrong password renders localised inline error

```gherkin
@PRD-007 @frontend
Scenario: Wrong password keeps the admin on the login page with an error
  Given the admin opens "/admin/login"
  When the admin submits the form with "dpo@example.com" and "wrong"
  And POST /api/auth/login responds 401 {"detail":"invalid_credentials"}
  Then the form remains visible
  And an inline error reads "Nieprawidłowy email lub hasło"
  And the submit button regains its enabled state once the user edits a field
```

#### Scenario: Login form blocks submit when the schema is invalid

```gherkin
@PRD-007 @frontend
Scenario: Empty email field disables submit
  Given the admin opens "/admin/login"
  When the email field is empty
  And the password field has content
  Then the Submit button is disabled
  And no network request is made on attempted submission via keyboard Enter
```

### Requirement: Protected admin routes require an in-memory access token

The `/admin` and `/admin/incidents/:public_id` routes SHALL be wrapped
by `<AdminProtectedLayout />` which gates rendering on
`accessToken !== null`. While the initial silent
`POST /api/auth/refresh` is in flight the layout SHALL render a
loading state. If the refresh resolves 401, the layout SHALL redirect
to `/admin/login`. The route guard MUST NOT read or write
`localStorage` for auth state (PRD-027).

#### Scenario: Hard refresh on a protected page silently re-authenticates

```gherkin
@PRD-007 @PRD-027 @frontend
Scenario: Hard refresh restores the session via refresh cookie
  Given the admin had previously logged in (refresh cookie present)
  When the admin reloads "/admin/incidents/AHE-2026-042"
  Then AdminProtectedLayout renders a spinner
  And POST /api/auth/refresh is sent with credentials: "include"
  And on HTTP 200 the new access_token is stored in AuthContext
  And the detail page renders within one render cycle
```

#### Scenario: Failed refresh redirects to login

```gherkin
@PRD-007 @PRD-026 @frontend
Scenario: Expired refresh cookie sends the admin back to login
  Given there is no valid refresh cookie
  When the admin opens "/admin"
  And POST /api/auth/refresh responds 401
  Then AdminProtectedLayout navigates to "/admin/login"
  And the AuthContext access_token is null
  And the react-query cache has been cleared
```

### Requirement: Logout revokes the refresh token and clears client state

The header SHALL expose a "Wyloguj" button. Clicking it SHALL call
`POST /api/auth/logout` (with `credentials: "include"`), clear the
in-memory access token, call `queryClient.clear()`, and navigate to
`/admin/login`. The button SHALL be reachable by keyboard via Tab.

#### Scenario: Logout drops auth state and revokes server-side refresh

```gherkin
@PRD-026 @PRD-027 @frontend
Scenario: Admin logs out
  Given an authenticated admin on "/admin"
  When the admin clicks "Wyloguj"
  Then POST /api/auth/logout is sent and resolves 204
  And the in-memory access_token becomes null
  And queryClient.getQueryData(["incidents"]) returns undefined
  And the browser is at "/admin/login"
  And a subsequent silent refresh attempt resolves 401 because the server revoked the refresh token
```

### Requirement: The typed fetch wrapper refreshes the access token once on 401

`apiFetch<T>` SHALL transparently call `POST /api/auth/refresh`
exactly once when a request returns HTTP 401 with body
`{"detail":"token_expired"}`, swap in the new access token, and
replay the original request. Concurrent 401s SHALL share a single
in-flight refresh promise (re-entrancy guard). If the refresh itself
returns 401 OR the replay returns 401, the wrapper SHALL clear the
auth state and emit a redirect-to-login event.

#### Scenario: Expired access token is refreshed transparently

```gherkin
@PRD-007 @PRD-027 @frontend
Scenario: GET /api/incidents returns 401 token_expired and is replayed
  Given an authenticated session whose access_token JWT has expired
  When the dashboard calls apiFetch("/api/incidents")
  And the first response is 401 {"detail":"token_expired"}
  Then apiFetch issues POST /api/auth/refresh once
  And on HTTP 200 the new access_token is written into AuthContext
  And apiFetch replays the original GET /api/incidents with the new token
  And the dashboard renders the resulting incident list
```

#### Scenario: Refresh failure logs the admin out

```gherkin
@PRD-007 @PRD-026 @frontend
Scenario: Refresh attempt failure clears state and redirects
  Given an authenticated session whose access_token has expired
  And the refresh cookie is no longer valid
  When the dashboard calls apiFetch("/api/incidents")
  And the first response is 401 {"detail":"token_expired"}
  And the subsequent POST /api/auth/refresh returns 401
  Then apiFetch clears the in-memory access_token
  And the redirect-to-login event is emitted exactly once
  And the browser navigates to "/admin/login"
```

### Requirement: Dashboard renders a paginated, filterable incident list

The `/admin` page SHALL call `GET /api/incidents` with query parameters
derived from the URL search string (`status`, `risk_level`, `date_from`,
`date_to`, `reporter_email`, `limit`, `offset`) and render the response
in a table with columns: public_id, status (`<StatusBadge>`),
risk_level (`<RiskLevelPill>`), report_date, org_name, reporter_email
(or "[anonimowy]"). Filter state SHALL round-trip through the URL so
the view is shareable. Pagination SHALL expose previous / next /
absolute-page controls. The table row SHALL be a link to
`/admin/incidents/:public_id`.

#### Scenario: Dashboard renders the list returned by slice-admin-review

```gherkin
@PRD-008 @frontend
Scenario: Dashboard renders 5 incidents with default filters
  Given an authenticated admin
  And GET /api/incidents?limit=20&offset=0 returns 5 items with mixed statuses
  When the admin opens "/admin"
  Then the table renders 5 rows
  And each row shows public_id, a coloured StatusBadge, a RiskLevelPill, report_date, and org_name
  And the pagination control reports "1-5 z 5"
```

#### Scenario: Filter changes round-trip through the URL

```gherkin
@PRD-008 @frontend
Scenario: Selecting status=IN_REVIEW updates the URL and re-fetches
  Given an authenticated admin on "/admin"
  When the admin selects "IN_REVIEW" in the status filter
  Then the URL becomes "/admin?status=IN_REVIEW&limit=20&offset=0"
  And GET /api/incidents?status=IN_REVIEW&limit=20&offset=0 is requested
  And the table re-renders with only IN_REVIEW rows
```

#### Scenario: Anonymous incidents show "[anonimowy]" in the reporter column

```gherkin
@PRD-008 @frontend
Scenario: Anonymous reporter renders localised placeholder
  Given an incident with reporter_anonymous=true and reporter_email=null
  When the row renders on "/admin"
  Then the reporter_email cell shows "[anonimowy]"
  And the cell carries aria-label="Zgłoszenie anonimowe"
```

#### Scenario: Pagination jumps to next page via the offset query param

```gherkin
@PRD-008 @frontend
Scenario: Next-page click advances offset by limit
  Given the dashboard reports total=25, limit=10, offset=0
  When the admin clicks the "Następna" pagination button
  Then the URL contains "limit=10&offset=10"
  And GET /api/incidents?limit=10&offset=10 is requested
```

### Requirement: Incident detail page renders all sections and the audit timeline

The `/admin/incidents/:public_id` page SHALL call
`GET /api/incidents/{public_id}` and render every section (A–J) of
the returned payload in collapsible panels, plus a header strip
containing `<StatusBadge>`, `<RiskLevelPill>`, `report_date`, and
`org_name`. The page SHALL render the `audit_timeline` array via
`<AuditTimeline />` (read-only, oldest-first, DFIR-IRIS-style vertical
list) per PRD-019.

#### Scenario: Detail page renders complete incident

```gherkin
@PRD-009 @PRD-023 @frontend
Scenario: Detail page renders all sections for AHE-2026-042
  Given an authenticated admin
  And GET /api/incidents/AHE-2026-042 returns a fully populated detail with 3 audit_events
  When the admin opens "/admin/incidents/AHE-2026-042"
  Then the header shows public_id "AHE-2026-042", a StatusBadge, and a RiskLevelPill
  And panels for sections A through J render
  And the AuditTimeline lists 3 entries sorted oldest-first
  And the AuditTimeline has no edit, PATCH, or delete affordances
```

#### Scenario: Unknown public_id renders a 404 message

```gherkin
@PRD-009 @frontend
Scenario: Detail page handles 404
  Given an authenticated admin
  When GET /api/incidents/AHE-2026-999 returns 404
  Then the page renders the localised "Nie znaleziono zgłoszenia" empty state
  And a link to "/admin" is rendered
```

### Requirement: PATCH form mutates incident state and refreshes the timeline

The detail page SHALL embed `<IncidentPatchForm />` (React Hook Form +
Zod). It SHALL allow changing `status`, `internal_note`,
`risk_level`, `supervisory_authority_notified`, and
`supervisory_notification_date`. On submit it SHALL POST to
`PATCH /api/incidents/{public_id}`. On HTTP 200 it SHALL invalidate
the `["incident", public_id]` and `["audit", public_id]` react-query
keys so the timeline reflects the new audit event. Backend
validation errors (HTTP 422) SHALL be mapped to per-field errors via
`<FieldError />`.

#### Scenario: Status change writes a STATUS_CHANGED audit event visible in the timeline

```gherkin
@PRD-010 @PRD-019 @frontend
Scenario: Admin escalates an incident to UODO and the timeline updates
  Given an authenticated admin on "/admin/incidents/AHE-2026-042"
  And the incident is currently status=IN_REVIEW
  When the admin selects status="ESCALATED_UODO" and submits the form
  And PATCH /api/incidents/AHE-2026-042 returns 200 with the new state
  Then the header StatusBadge re-renders as ESCALATED_UODO
  And the AuditTimeline gains a new entry of event_type=STATUS_CHANGED
  And the new entry shows "IN_REVIEW → ESCALATED_UODO"
```

#### Scenario: Internal note (≤ 2000 chars) is appended and rendered in the timeline

```gherkin
@PRD-011 @PRD-019 @frontend
Scenario: Admin adds an internal note
  Given an authenticated admin on "/admin/incidents/AHE-2026-011"
  When the admin types "Potwierdzone naruszenie. 250 klientów." into the note textarea
  And submits the PATCH form
  And PATCH /api/incidents/AHE-2026-011 returns 200
  Then the AuditTimeline gains a NOTE_ADDED entry whose payload preview shows "Potwierdzone naruszenie. 250 klientów."
  And the textarea is cleared
```

#### Scenario: Risk-level override pill updates immediately

```gherkin
@PRD-012 @PRD-019 @frontend
Scenario: Admin sets risk_level to HIGH
  Given an authenticated admin on "/admin/incidents/AHE-2026-012"
  And the current risk_level is MEDIUM
  When the admin chooses risk_level=HIGH and submits the form
  And PATCH /api/incidents/AHE-2026-012 returns 200
  Then the header RiskLevelPill renders HIGH (orange)
  And the AuditTimeline gains a RISK_LEVEL_SET entry containing the new pill
```

### Requirement: Conditional supervisory-date validator mirrors PRD-033

The PATCH form's Zod schema SHALL enforce: when
`supervisory_authority_notified` is `true`, `supervisory_notification_date`
is required and SHALL be on or before today. When `false` or unset, the
date field is optional. The form SHALL disable the submit button while
the schema is invalid and render the localised error linked via
`aria-describedby`.

#### Scenario: Toggle ON without date keeps the submit disabled

```gherkin
@PRD-033 @frontend
Scenario: supervisory_authority_notified=true with empty date blocks submit
  Given an authenticated admin on "/admin/incidents/AHE-2026-033"
  When the admin checks "Zgłoszono do UODO"
  And leaves the date field empty
  Then the Submit button is disabled
  And the date field shows the localised error "Wymagane, gdy zgłoszenie do UODO jest zaznaczone."
  And no PATCH request is sent
```

#### Scenario: Future date is rejected client-side

```gherkin
@PRD-033 @frontend
Scenario: Future supervisory_notification_date is rejected before network
  Given an authenticated admin on "/admin/incidents/AHE-2026-033"
  And today's date is 2026-05-11
  When the admin checks "Zgłoszono do UODO"
  And types "2026-12-31" into the date field
  Then the Submit button is disabled
  And the date field shows "Data nie może być w przyszłości."
  And no PATCH request is sent
```

#### Scenario: Valid date allows the PATCH to succeed

```gherkin
@PRD-033 @frontend
Scenario: Today's date passes validation and submits
  Given an authenticated admin on "/admin/incidents/AHE-2026-033"
  And today's date is 2026-05-11
  When the admin checks "Zgłoszono do UODO" and selects "2026-05-11"
  And clicks Submit
  Then PATCH /api/incidents/AHE-2026-033 is sent with both fields set
  And on HTTP 200 the AuditTimeline shows a SUPERVISORY_DATE_SET (or STATUS_CHANGED) entry
```

### Requirement: Audit timeline renders read-only DFIR-IRIS-style history

`<AuditTimeline />` SHALL render the `audit_timeline` array
oldest-first with one row per event. Each row SHALL show event_type,
actor (display label derived from `actor_id`), local timestamp (with
ISO-8601 string in `title`), and an event-type-specific payload
renderer (status delta, note preview, attachment filename, risk pill,
or "IP anonimizowane" system-job label). The component MUST NOT
render any edit, delete, or PATCH affordance (PRD-019, PRD-020).

#### Scenario: Timeline payload renderers cover all current event types

```gherkin
@PRD-019 @frontend
Scenario: Timeline renders one row per event with the right payload
  Given an incident whose audit_timeline contains entries of types: INCIDENT_CREATED, STATUS_CHANGED, NOTE_ADDED, RISK_LEVEL_SET, ATTACHMENT_UPLOADED, EXPORT_UODO_DRAFT, IP_ANONYMISED
  When the AuditTimeline renders
  Then exactly 7 rows are rendered
  And the STATUS_CHANGED row shows "old → new"
  And the NOTE_ADDED row shows the first 200 characters of the note
  And the RISK_LEVEL_SET row shows a RiskLevelPill
  And the ATTACHMENT_UPLOADED row shows the filename
  And the IP_ANONYMISED row shows "IP anonimizowane (job systemowy)"
  And no button labelled "Edytuj", "Usuń", or "Zmień" appears in the component
```

### Requirement: Attachment manager uploads, lists and downloads files

`<AttachmentManager />` SHALL list attachments by calling
`GET /api/incidents/{public_id}/attachments`. The dropzone SHALL POST
files as `multipart/form-data` to
`POST /api/incidents/{public_id}/attachments` with upload progress.
Each list row SHALL provide a download button that calls
`GET /api/incidents/{public_id}/attachments/{id}/download` and
triggers a browser download. Backend MIME / size / count errors
(HTTP 413 / 415 / 409 from `slice-attachments`) SHALL be surfaced
inline in the dropzone area.

#### Scenario: Drag-drop upload triggers progress and refreshes the list

```gherkin
@PRD-013 @frontend
Scenario: Admin drops a 2 MB PDF and the list refreshes
  Given an authenticated admin on "/admin/incidents/AHE-2026-042" with no existing attachments
  When the admin drops "evidence.pdf" (2 MB, application/pdf) onto the dropzone
  Then a progress indicator renders while the upload is in flight
  And POST /api/incidents/AHE-2026-042/attachments is sent as multipart/form-data
  And on HTTP 201 the attachments list contains one row showing "evidence.pdf" and "application/pdf"
```

#### Scenario: 11 MB file is rejected inline before upload completes

```gherkin
@PRD-013 @frontend
Scenario: Backend size-limit error surfaces inline
  Given an authenticated admin on the detail page
  When the admin uploads an 11 MB file
  And POST /api/incidents/AHE-2026-042/attachments responds 413
  Then an inline error reads "Plik przekracza dopuszczalny rozmiar 10 MB"
  And the attachments list does not gain a new row
```

#### Scenario: Download button streams the file to the browser

```gherkin
@PRD-013 @frontend
Scenario: Admin downloads an attachment via the row button
  Given an attachment "report.pdf" listed on the detail page
  When the admin clicks the "Pobierz" button on the row
  Then GET /api/incidents/AHE-2026-042/attachments/{id}/download is sent
  And the response Content-Disposition triggers a browser download named "report.pdf"
```

### Requirement: CSV export button on the dashboard

The dashboard SHALL render an `<ExportCsvButton />` that triggers
`GET /api/incidents/export.csv`. The button SHALL show a spinner
while in flight. On HTTP 200 it SHALL synthesise a download named
per the `Content-Disposition` header (defaulting to
`incident-register-<timestamp>.csv`). On error it SHALL render a
toast.

#### Scenario: Export-CSV click downloads the register

```gherkin
@PRD-014 @frontend
Scenario: Admin exports the register
  Given an authenticated admin on "/admin"
  When the admin clicks "Eksport rejestru (CSV)"
  Then GET /api/incidents/export.csv is sent with credentials: "include"
  And the response Content-Type is "text/csv"
  And a browser download is triggered with filename starting with "incident-register-"
  And the dashboard table is not re-fetched (filters preserved in URL)
```

### Requirement: PDF UODO-draft export button on the detail page

The detail page SHALL render an `<ExportPdfButton />` that triggers
`GET /api/incidents/{public_id}/export-uodo-draft.pdf`. The button
SHALL show a spinner while in flight. On HTTP 200 it SHALL trigger a
browser download named `uodo-draft-<public_id>.pdf`. On error it
SHALL render a toast.

#### Scenario: Export-PDF click downloads the UODO draft

```gherkin
@PRD-015 @frontend
Scenario: Admin exports the UODO draft for a single incident
  Given an authenticated admin on "/admin/incidents/AHE-2026-042"
  When the admin clicks "Eksport projektu UODO (PDF)"
  Then GET /api/incidents/AHE-2026-042/export-uodo-draft.pdf is sent
  And the response Content-Type is "application/pdf"
  And the browser downloads a file named "uodo-draft-AHE-2026-042.pdf"
  And the detail view remains visible and unchanged
```

### Requirement: Refresh token MUST NOT be reachable from JavaScript

The frontend SHALL NEVER write the refresh token to `localStorage`,
`sessionStorage`, `IndexedDB`, an in-memory store, or any other
JavaScript-readable surface. It SHALL rely on the backend's
`HttpOnly; SameSite=Strict; Secure; Path=/api/auth` cookie set by
`slice-auth` and SHALL set `credentials: "include"` on requests to
`/api/auth/*` so the browser attaches the cookie automatically.

#### Scenario: Storage and document.cookie are clean after login

```gherkin
@PRD-027 @frontend
Scenario: PRD-027 surface audit — no refresh token leaks into JS-reachable storage
  Given an authenticated admin who has just logged in
  When the test inspects browser storage
  Then localStorage.length equals 0
  And sessionStorage.length equals 0
  And document.cookie does NOT contain "refresh_token"
  And the AuthContext exposes only "accessToken" and never "refreshToken"
```

### Requirement: Status and risk-level primitives encode both colour and text

`<StatusBadge />` and `<RiskLevelPill />` SHALL each render a
coloured background AND a short text label, so users who cannot
perceive the colour still receive the signal. Each SHALL expose an
`aria-label` containing the localised long-form status / level name.

#### Scenario: StatusBadge encodes status by colour AND text

```gherkin
@PRD-008 @PRD-009 @frontend
Scenario: StatusBadge for ESCALATED_UODO is red and labelled
  When a StatusBadge for status=ESCALATED_UODO renders
  Then the visible text is "ESCALATED_UODO" or its localised equivalent
  And the background colour matches the red palette token
  And aria-label is "Status: zgłoszone do UODO"
```

#### Scenario: RiskLevelPill encodes risk by colour AND text

```gherkin
@PRD-012 @frontend
Scenario: RiskLevelPill for HIGH is orange and labelled
  When a RiskLevelPill for level=HIGH renders
  Then the visible text reads "HIGH" or its localised equivalent
  And the background colour matches the orange palette token
  And aria-label is "Poziom ryzyka: wysoki"
```

### Requirement: AppRoutes wires the admin shell

`frontend/src/routes/AppRoutes.tsx` SHALL register `/admin/login`
(public), `/admin` (protected, dashboard), and
`/admin/incidents/:public_id` (protected, detail). The protected
routes SHALL be nested under `<AdminProtectedLayout />`. The route
table MUST NOT import from individual admin features beyond the
public exports of each feature's `index.ts` (route-level composition
only).

#### Scenario: All three admin routes resolve to the correct components

```gherkin
@PRD-007 @PRD-008 @PRD-009 @frontend
Scenario: Navigation matches the three admin routes
  Given the app is mounted at "/"
  When the test navigates to "/admin/login"
  Then the LoginPage component renders
  When the test navigates to "/admin" with an authenticated session
  Then the DashboardPage component renders inside AdminProtectedLayout
  When the test navigates to "/admin/incidents/AHE-2026-042" with an authenticated session
  Then the IncidentDetailPage component renders inside AdminProtectedLayout
```

---

<!-- chore-quality-pass (2026-05-11) -->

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

---

<!-- chore-frontend-enum-labels (2026-05-11) -->

### Requirement: Admin incident-detail renders enum values as Polish short labels

`<IncidentSections>` SHALL translate every backend enum value into a short Polish label before display. Affected fields: `report_type`, `reporter_role`, `breach_type` (array), `breach_cause`, `incident_detection_source`, `affected_persons_categories` (array), `data_categories` (array), `consequences` (array). The raw `SCREAMING_SNAKE_CASE` identifiers SHALL NOT appear in the rendered DOM for these fields under any normal flow. When the backend returns a value the dictionary does not recognise, the UI SHALL fall back to the raw string AND log one `console.warn` per unknown value per session (development builds only).

#### Scenario: breach_type CONFIDENTIALITY renders as Polish short label

`@PRD-009 @frontend`

- **WHEN** the detail page receives a payload with `breach_type=["CONFIDENTIALITY"]`
- **THEN** the rendered "Typ naruszenia" cell contains the substring "Naruszenie poufności"
- **AND** the rendered DOM does NOT contain the substring "CONFIDENTIALITY" for that cell

#### Scenario: Array of breach_type values renders as comma-separated Polish labels

`@PRD-009 @frontend`

- **WHEN** the detail page receives `breach_type=["CONFIDENTIALITY", "AVAILABILITY"]`
- **THEN** the rendered cell value is `"Naruszenie poufności, Naruszenie dostępności"`
- **AND** the order of the labels matches the order of the input array

#### Scenario: report_type and breach_cause render as Polish short labels

`@PRD-009 @frontend`

- **WHEN** the detail page receives `report_type="PRELIMINARY"` AND `breach_cause="HUMAN_ERROR"`
- **THEN** the "Typ zgłoszenia" cell contains "Wstępne" (or equivalent short Polish phrase)
- **AND** the "Przyczyna" cell contains "Błąd ludzki" (or equivalent short Polish phrase)
- **AND** neither cell contains the substring `"PRELIMINARY"` or `"HUMAN_ERROR"` in the rendered DOM

#### Scenario: Unknown enum value falls back to the raw string with a dev console warning

`@PRD-009 @frontend`

- **WHEN** the detail page receives `breach_cause="UNKNOWN_FUTURE_VALUE"` (a value the dictionary does not recognise)
- **THEN** the rendered "Przyczyna" cell contains the literal string `"UNKNOWN_FUTURE_VALUE"`
- **AND** in a development build the browser console contains exactly one `console.warn` mentioning `"UNKNOWN_FUTURE_VALUE"`
- **AND** the page does not crash and other sections render normally

#### Scenario: null or missing enum value renders as the standard placeholder

`@PRD-009 @frontend`

- **WHEN** the detail page receives `breach_cause=null`
- **THEN** the "Przyczyna" cell renders the same em-dash placeholder used elsewhere for null fields
- **AND** no console warning is emitted (null is an expected, supported state)
