## ADDED Requirements

### Requirement: /report page mounts AppHeader and AppFooter chrome

The `/report` route SHALL mount `<SkipToMain>`, `<AppHeader>`, and `<AppFooter>` around the form. Previously the route had its own bespoke header/footer chrome; this requirement aligns the report page with the rest of the application's identity (UODOprep wordmark + civic footer).

#### Scenario: Report page renders the application chrome

`@PRD-001 @frontend`

- **WHEN** the visitor opens `/report`
- **THEN** the document contains exactly one `<AppHeader>` element
- **AND** exactly one `<AppFooter>` element
- **AND** the `<AppHeader>` contains the UODOprep wordmark and the navigation
- **AND** the `<AppFooter>` contains the "WCAG 2.2 AA · Polska wersja językowa" label

#### Scenario: Skip-to-main link works on /report

`@PRD-024 @frontend`

- **WHEN** the visitor opens `/report` and presses Tab once
- **THEN** the focused element is the skip-to-main link
- **AND** activating it moves focus to the page `<main>` element

---

### Requirement: /report page intro shell mirrors lovable's report chrome

The `/report` page SHALL render an intro shell ABOVE the existing form. The intro shell SHALL contain (in this order): a `<Link to="/">` with accessible name matching "Powrót na stronę główną" prefixed by a left-arrow character (the link uses `text-sm text-muted-foreground` styling); an `<h1>` whose text content matches "Formularz zgłoszenia"; an intro paragraph with `text-lg leading-relaxed text-muted-foreground` styling explaining that the form has ten sections A–J and that the visitor may remain anonymous; a `<div>` callout card styled with `border-l-4 border-primary bg-primary-50 p-5 text-sm text-primary-900` containing a clock icon (`aria-hidden="true"`) and a body that bolds the literal string "Termin 72 godzin (RODO Art. 33(1))." and explains that the deadline is non-negotiable. The intro shell SHALL appear ABOVE the existing `<form>` element; the form body SHALL render BELOW the callout card without functional changes.

#### Scenario: /report intro renders the back-link and headline

`@PRD-001 @frontend`

- **WHEN** the visitor opens `/report`
- **THEN** the document contains a `<a>` whose accessible name matches "Powrót na stronę główną"
- **AND** that link's `href` is `/`
- **AND** the document contains an `<h1>` whose text content matches "Formularz zgłoszenia"

#### Scenario: /report intro renders the 72h callout card

`@PRD-001 @frontend`

- **WHEN** the visitor opens `/report`
- **THEN** the document contains an element with the class string containing "border-l-4" and "border-primary"
- **AND** the same element contains the literal text "Termin 72 godzin (RODO Art. 33(1))."
- **AND** the same element contains an inline `<svg>` icon marked `aria-hidden="true"`

---

### Requirement: /report form body is preserved unchanged below the intro shell

The existing `<IncidentFormPage>` form body, its sections A–J, the React Hook Form + Zod schemas, the `useIncidentForm` and `useSubmitIncident` hooks, the conditional validation rules, the inline error rendering, the submit handler, and the `ConfirmationView` SHALL be PRESERVED unchanged in behavior. The visual port SHALL only change the OUTER markup wrapping the form. The form SHALL continue to render at least 30 visible labelled inputs across sections A–J. Submitting the form SHALL continue to call the existing backend endpoint and transition to the confirmation view on success.

#### Scenario: Form body still renders all sections

`@PRD-001 @frontend`

- **WHEN** the visitor opens `/report` after the visual port
- **THEN** the form contains at least 30 visible labelled inputs
- **AND** the inputs are distributed across sections A, B, C, D, E, F, G, H, J as before
- **AND** the `<form>` element appears BELOW the intro callout in the DOM order

#### Scenario: Form submission still reaches the confirmation view

`@PRD-001 @PRD-024 @frontend`

- **WHEN** a valid form is submitted with all required sections filled in
- **AND** the backend returns HTTP 201 with the issued `public_id`
- **THEN** the page transitions to the `<ConfirmationView>` rendering the `public_id`
- **AND** the chrome (`<AppHeader>`, `<AppFooter>`) remains rendered on the confirmation view as well

## MODIFIED Requirements

### Requirement: Public form route is reachable without authentication

The system SHALL render the breach-report form at the public URL `/report` without requiring a session, cookie, JWT, or any other authentication artifact. The route SHALL be mounted in `frontend/src/routes/AppRoutes.tsx` and SHALL NOT be wrapped in any auth guard. The route SHALL also mount `<SkipToMain>`, `<AppHeader>`, and `<AppFooter>` around the form (added by this change). Implements PRD-001 (frontend half).

#### Scenario: Visitor reaches /report without a login prompt

`@PRD-001 @frontend`

- **WHEN** the visitor navigates to `/report` with no `Authorization` header, no cookies, and no localStorage tokens
- **THEN** the `<IncidentFormPage>` component renders
- **AND** no login form is shown anywhere on the page
- **AND** the document contains a visible top-level heading equivalent to "Formularz zgłoszenia"
- **AND** the form contains at least 30 visible labelled inputs distributed across sections A, B, C, D, E, F, G, H, J

#### Scenario: Visitor can navigate from home to /report

`@PRD-001 @frontend`

- **WHEN** the visitor lands on `/` (the home page) and activates the "Rozpocznij zgłoszenie" call-to-action link
- **THEN** the router transitions to `/report`
- **AND** the form mounts with focus placed on the first focusable interactive element (skip-link target or the first form field)
