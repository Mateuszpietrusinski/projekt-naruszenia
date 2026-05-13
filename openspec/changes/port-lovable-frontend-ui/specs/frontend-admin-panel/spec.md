## ADDED Requirements

### Requirement: /admin/login mounts AppHeader and AppFooter chrome

The `/admin/login` route SHALL mount `<SkipToMain>`, `<AppHeader>`, and `<AppFooter>` around the login card. Previously the route had its own bespoke chrome; this requirement aligns the login surface with the rest of the application's identity. The `<AppHeader>` SHALL render the same "UODOprep" wordmark + 5-item navigation as on the landing page. The "Panel IOD" nav link SHALL be the current route — it MAY render with `aria-current="page"` for clarity.

#### Scenario: /admin/login renders the application chrome

`@PRD-007 @frontend`

- **WHEN** the visitor opens `/admin/login`
- **THEN** the document contains exactly one `<AppHeader>` element
- **AND** exactly one `<AppFooter>` element
- **AND** the `<AppHeader>` contains the UODOprep wordmark and the navigation
- **AND** the navigation contains a link with the accessible name "Panel IOD" pointing to `/admin/login`

#### Scenario: /admin and /admin/incidents/* also render the chrome

`@PRD-009 @PRD-013 @frontend`

- **WHEN** an authenticated admin opens `/admin` or `/admin/incidents/<id>`
- **THEN** the rendered tree contains exactly one `<AppHeader>` element
- **AND** exactly one `<AppFooter>` element
- **AND** the chrome renders identically to `/` and `/report`

---

### Requirement: /admin/login card surface mirrors lovable's admin-login chrome

The `/admin/login` page SHALL render the login form inside a centered card with the following structure: a `<main class="mx-auto max-w-md px-5 py-20">` wrapper; a `<div class="rounded-xl border border-border bg-surface p-8 shadow-civic-md">` card; a header block with a primary-tinted square (`grid h-10 w-10 place-items-center rounded-md bg-primary-50 text-primary`) containing the shield-lock SVG glyph, plus an `<h1 class="text-2xl font-bold tracking-tight">` with the text "Panel IOD", plus a subtitle `<p class="text-sm text-muted-foreground">` with the text "Wyłącznie dla Inspektorów Ochrony Danych"; below the header, the existing `<form>` with re-styled inputs. Each form input SHALL use the lovable input styling: `mt-2 w-full rounded-md border border-border bg-surface px-3 py-2.5 text-base text-foreground placeholder:text-muted-foreground focus:border-primary`. The submit button SHALL use `bg-primary text-primary-foreground shadow-civic-md` styling matching lovable's CTA convention.

#### Scenario: Admin login card shows the Panel IOD header

`@PRD-007 @frontend`

- **WHEN** the visitor opens `/admin/login`
- **THEN** the document contains an `<h1>` whose text content matches "Panel IOD"
- **AND** the document contains a paragraph whose text content matches "Wyłącznie dla Inspektorów Ochrony Danych"
- **AND** the document contains an inline `<svg>` glyph (the shield-lock icon) adjacent to the headline

#### Scenario: Admin login inputs adopt lovable styling

`@PRD-007 @PRD-024 @frontend`

- **WHEN** the login form renders
- **THEN** the email input has the Tailwind class string containing "border-border" and "bg-surface" and "rounded-md"
- **AND** the password input has the same class string structure
- **AND** the submit button has the Tailwind class string containing "bg-primary" and a "shadow-civic" shadow utility

---

### Requirement: Admin login form auth wiring is preserved unchanged

The existing login form (React Hook Form + Zod, POST `/api/auth/login` with `credentials: "include"`, in-memory `AuthContext` storage of the access token, redirect to saved `from` or `/admin`, localised "invalid_credentials" on 401, rate-limit handling on 429) SHALL be PRESERVED. The visual port SHALL only change the markup wrapping the form and the Tailwind classes on the form inputs and submit button. The submit handler, schema validation, error rendering, JWT handling, silent refresh, `AdminProtectedLayout`, and `authBridge` SHALL NOT be changed by this change.

#### Scenario: Successful login still redirects to /admin

`@PRD-007 @PRD-026 @PRD-027 @frontend`

- **WHEN** an admin opens `/admin/login` and submits valid credentials
- **AND** POST `/api/auth/login` responds 200 with a JSON `access_token`
- **THEN** the access token is stored in `AuthContext` in memory only
- **AND** `localStorage.length` equals 0 after the response
- **AND** `document.cookie` does NOT contain the refresh token (HttpOnly is honoured)
- **AND** the browser navigates to `/admin`

#### Scenario: Wrong password still renders localised inline error

`@PRD-007 @frontend`

- **WHEN** the admin submits the form with incorrect credentials
- **AND** POST `/api/auth/login` responds 401 with `{"detail": "invalid_credentials"}`
- **THEN** the form remains visible
- **AND** an inline error reads "Nieprawidłowy email lub hasło"
- **AND** the submit button regains its enabled state once the user edits a field

## MODIFIED Requirements

### Requirement: Admin login form authenticates against `slice-auth`

The `/admin/login` page SHALL render a Polish-labelled email + password form (React Hook Form + Zod) inside a centered card (`max-w-md`, `rounded-xl`, `border border-border`, `bg-surface`, `shadow-civic-md`) styled to match `lovable-frontend/src/routes/admin/login.tsx`. The card SHALL be wrapped by the shared `<AppHeader>` + `<AppFooter>` chrome. On submit the form SHALL POST to `/api/auth/login` with `credentials: "include"`. On HTTP 200 it SHALL store the returned `access_token` in the in-memory `AuthContext` and navigate to the saved `from` location or `/admin`. On HTTP 401 it SHALL render the localised "invalid_credentials" message inline. On HTTP 429 it SHALL render the rate-limit message and disable the submit button for the `Retry-After` duration.

#### Scenario: Successful login redirects to dashboard

`@PRD-007 @PRD-026 @PRD-027 @frontend`

- **GIVEN** the admin opens `/admin/login`
- **AND** valid credentials `dpo@example.com` / `Sup3rS3cret!` are registered with slice-auth
- **WHEN** the admin fills the email and password fields
- **AND** the admin clicks "Zaloguj"
- **THEN** the POST /api/auth/login request is sent with credentials: "include"
- **AND** the response is HTTP 200 with a JSON access_token
- **AND** the access_token is stored in AuthContext in memory only
- **AND** localStorage.length equals 0
- **AND** document.cookie does NOT contain "refresh_token" (HttpOnly is honoured)
- **AND** the browser is at `/admin`

#### Scenario: Wrong password renders localised inline error

`@PRD-007 @frontend`

- **GIVEN** the admin opens `/admin/login`
- **WHEN** the admin submits the form with `dpo@example.com` and `wrong`
- **AND** POST /api/auth/login responds 401 `{"detail":"invalid_credentials"}`
- **THEN** the form remains visible
- **AND** an inline error reads "Nieprawidłowy email lub hasło"
- **AND** the submit button regains its enabled state once the user edits a field

#### Scenario: Login form blocks submit when the schema is invalid

`@PRD-007 @frontend`

- **GIVEN** the admin opens `/admin/login`
- **WHEN** the email field is empty
- **AND** the password field has content
- **THEN** the Submit button is disabled
- **AND** no network request is made on attempted submission via keyboard Enter

#### Scenario: Login page renders the lovable card chrome

`@PRD-007 @PRD-024 @frontend`

- **WHEN** the visitor opens `/admin/login`
- **THEN** the document contains the `<h1>` "Panel IOD"
- **AND** the document contains the subtitle "Wyłącznie dla Inspektorów Ochrony Danych"
- **AND** the document contains an inline shield-lock SVG glyph adjacent to the headline
- **AND** the form is contained inside an element with the class string containing "rounded-xl" and "shadow-civic"
