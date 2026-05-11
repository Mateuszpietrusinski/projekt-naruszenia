---
side: frontend
covers:
  - PRD-001
  - PRD-002
  - PRD-004
  - PRD-005
  - PRD-017
  - PRD-022
  - PRD-024
  - PRD-029
  - PRD-030
  - PRD-031
  - PRD-032
  - PRD-033
  - PRD-034
---

# Capability: frontend-public-form

## Purpose

Public, unauthenticated breach-report form mounted at `/report`. Collects every Art. 33 ust. 3 lit. a–d field documented in `docs/research/schema-formularza.md` sections A–J, enforces the same conditional validation rules the backend enforces (mirrors `slice-incident-intake`), surfaces field-level server errors via React Hook Form, and confirms each submission with the issued `public_id` plus a copy-to-clipboard control — directly addressing the `benchmarks.md` "po wysłaniu cisza" anti-pattern. Implements the frontend half of the listed PRDs; the backend half lives in capability `incident-intake`.

## Requirements

### Requirement: Public form route is reachable without authentication

The system SHALL render the breach-report form at the public URL `/report` without requiring a session, cookie, JWT, or any other authentication artifact. The route SHALL be mounted in `frontend/src/routes/AppRoutes.tsx` and SHALL NOT be wrapped in any auth guard. Implements PRD-001 (frontend half).

#### Scenario: Visitor reaches /report without a login prompt

`@PRD-001 @frontend`

- **WHEN** the visitor navigates to `/report` with no `Authorization` header, no cookies, and no localStorage tokens
- **THEN** the `<IncidentFormPage>` component renders
- **AND** no login form is shown anywhere on the page
- **AND** the document contains a visible top-level heading equivalent to "Zgłoszenie naruszenia"
- **AND** the form contains at least 30 visible labelled inputs distributed across sections A, B, C, D, E, F, G, H, J

#### Scenario: Visitor can navigate from home to /report

`@PRD-001 @frontend`

- **WHEN** the visitor lands on `/` (the home page) and activates the "Zgłoś naruszenie" call-to-action link
- **THEN** the router transitions to `/report`
- **AND** the form mounts with focus placed on the first focusable interactive element (skip-link target or the first form field)

---

### Requirement: Anonymous-mode toggle hides reporter identity fields

The system SHALL render a binary toggle (`reporter_anonymous`) in Section B. When toggled ON, the controls `reporter_first_name`, `reporter_last_name`, `reporter_email`, and `reporter_role` SHALL be removed from the DOM AND their values SHALL be omitted from the submitted JSON payload. When toggled OFF, those four controls SHALL appear, SHALL be marked required (visible asterisk + `aria-required="true"`), AND the Zod schema SHALL refuse to submit until all four have non-empty values. Implements PRD-002 + PRD-032 (frontend half).

#### Scenario: Anonymous toggle hides identifying fields

`@PRD-002 @frontend`

- **WHEN** the reporter toggles `reporter_anonymous` to ON
- **THEN** the inputs named `reporter_first_name`, `reporter_last_name`, `reporter_email`, and `reporter_role` are removed from the rendered DOM
- **AND** the submitted JSON body excludes those four keys entirely

#### Scenario: Identified toggle reveals required identity fields

`@PRD-002 @PRD-032 @frontend`

- **WHEN** the reporter toggles `reporter_anonymous` to OFF
- **THEN** inputs `reporter_first_name`, `reporter_last_name`, `reporter_email`, and `reporter_role` become visible
- **AND** each of those four inputs carries a visible required marker and `aria-required="true"`
- **AND** attempting to submit the form with any of those four fields empty surfaces an inline error on the empty field
- **AND** the submit request is NOT sent

---

### Requirement: Report type select offers staged submission options

The system SHALL render a `report_type` select in Section A with three Polish-labelled options whose values are `PRELIMINARY`, `COMPLETE`, and `SUPPLEMENTARY`. The default selection SHALL be `COMPLETE`. Implements PRD-004 (frontend half).

#### Scenario: Report type select renders three staged options

`@PRD-004 @frontend`

- **WHEN** the form mounts
- **THEN** the `report_type` select contains exactly three `<option>` elements with values `PRELIMINARY`, `COMPLETE`, `SUPPLEMENTARY`
- **AND** the initial selected option is `COMPLETE`

#### Scenario: Preliminary submission posts the chosen report_type

`@PRD-004 @frontend`

- **WHEN** the reporter selects `PRELIMINARY` and submits an otherwise valid form
- **THEN** the JSON body sent to `POST /api/incidents` contains `"report_type": "PRELIMINARY"`

---

### Requirement: Confirmation screen surfaces the issued public_id with copy-to-clipboard

The system SHALL, upon HTTP 201 from `POST /api/incidents`, render a confirmation view that displays the response field `public_id` as the primary on-screen element AND SHALL provide a copy-to-clipboard control that writes the `public_id` to `navigator.clipboard` and announces the success via an `aria-live="polite"` region. The confirmation view SHALL also expose a link "Złóż kolejne zgłoszenie" that resets the form to its initial blank state. Implements PRD-005 (frontend half) and addresses `benchmarks.md` anti-pattern "po wysłaniu cisza".

#### Scenario: Successful submission renders public_id prominently

`@PRD-005 @frontend`

- **WHEN** the server returns HTTP 201 with body `{ "public_id": "AHE-2026-042", "status": "SUBMITTED" }`
- **THEN** the editing form is unmounted
- **AND** the `<ConfirmationView>` is rendered
- **AND** the text `AHE-2026-042` is visible inside a `<code>` element with `aria-label="numer zgłoszenia"`
- **AND** a button labelled "Skopiuj numer zgłoszenia" is present

#### Scenario: Copy button writes to clipboard and announces success

`@PRD-005 @PRD-024 @frontend`

- **WHEN** the reporter activates the "Skopiuj numer zgłoszenia" button
- **THEN** `navigator.clipboard.writeText` is called with the exact `public_id` value
- **AND** the `<output role="status" aria-live="polite">` element contains the Polish text "Numer zgłoszenia skopiowany"

---

### Requirement: Section J consent and declaration checkboxes gate submission

The system SHALL include two mandatory checkboxes in Section J: `consent_data_processing` and `declaration_truthfulness`. Both SHALL be unchecked by default. The submit button SHALL be disabled (rendered with `disabled` attribute AND `aria-disabled="true"`) until BOTH checkboxes are checked. Attempting submission while either is unchecked SHALL surface an accessible inline error identifying which checkbox is missing. The legal text of the consent clause SHALL be the canonical Polish information notice exported from `schemas/consentText.ts`. Implements PRD-022 (frontend half).

#### Scenario: Submit button disabled until both Section J checkboxes are checked

`@PRD-022 @frontend`

- **WHEN** the form is otherwise valid and `consent_data_processing` is checked but `declaration_truthfulness` is unchecked
- **THEN** the submit button is rendered with the `disabled` attribute
- **AND** the submit button has `aria-disabled="true"`
- **AND** no request is sent on click

#### Scenario: Both checkboxes checked enables submission

`@PRD-022 @frontend`

- **WHEN** the form is otherwise valid AND both `consent_data_processing` and `declaration_truthfulness` are checked
- **THEN** the submit button is enabled
- **AND** activating it issues a `POST /api/incidents` request whose JSON body contains `"consent_data_processing": true` and `"declaration_truthfulness": true`

#### Scenario: Unchecking a checkbox after a failed submit surfaces a Polish inline error

`@PRD-022 @frontend`

- **WHEN** the reporter unchecks `consent_data_processing` and then attempts to click submit
- **THEN** an inline error message in Polish appears next to the checkbox stating that consent is required
- **AND** the error is associated with the checkbox via `aria-describedby`
- **AND** focus moves to the unchecked checkbox

---

### Requirement: Late submission requires a delay justification (PRD-029 client mirror)

The system SHALL compute the difference between today (the implicit `report_date`) and the user-supplied `incident_detected_date`. When that difference exceeds 72 hours, the field `notification_delay_reason` SHALL become required (20–1000 characters). The Zod schema SHALL refuse the submission until a non-empty value of valid length is provided. A backend HTTP 422 referencing `notification_delay_reason` SHALL be surfaced field-locally via React Hook Form `setError`. Implements PRD-029 (frontend mirror).

#### Scenario: Submitting a 5-day-old detection without delay reason fails client-side

`@PRD-029 @frontend`

- **WHEN** the reporter sets `incident_detected_date` to 5 days before today, leaves `notification_delay_reason` blank, and clicks submit
- **THEN** an inline error appears on the `notification_delay_reason` field
- **AND** no request is sent to the backend
- **AND** focus moves to the `notification_delay_reason` textarea

#### Scenario: Filling in a delay reason allows submission

`@PRD-029 @frontend`

- **WHEN** the reporter sets `incident_detected_date` to 5 days before today AND types 50 characters of Polish text into `notification_delay_reason`
- **THEN** the inline error clears
- **AND** clicking submit issues a `POST /api/incidents` request containing the typed value

---

### Requirement: breach_cause = OTHER requires breach_cause_detail (PRD-030 client mirror)

The system SHALL render a textarea `breach_cause_detail` (max 1000 characters) that is required and visible IF AND ONLY IF the user selects `breach_cause = OTHER`. When `breach_cause` is any other enum value, `breach_cause_detail` SHALL be hidden and SHALL NOT be included in the submitted payload. Implements PRD-030 (frontend mirror).

#### Scenario: OTHER cause reveals the detail textarea as required

`@PRD-030 @frontend`

- **WHEN** the reporter selects `breach_cause = OTHER`
- **THEN** the textarea `breach_cause_detail` becomes visible with `aria-required="true"`
- **AND** clicking submit with an empty `breach_cause_detail` raises an inline error on that field

#### Scenario: Non-OTHER cause hides the detail textarea

`@PRD-030 @frontend`

- **WHEN** the reporter switches `breach_cause` from `OTHER` to `HUMAN_ERROR`
- **THEN** the `breach_cause_detail` textarea is removed from the DOM
- **AND** the submitted JSON body excludes the `breach_cause_detail` key

---

### Requirement: subjects_notified = FALSE requires subjects_notification_reason (PRD-031 client mirror)

The system SHALL conditionally require `subjects_notification_reason` (max 1000 characters) whenever `subjects_notified = FALSE`. When `subjects_notified = TRUE`, the field SHALL remain visible (so the admin can record the wording of the notification later) but SHALL NOT be required. Implements PRD-031 (frontend mirror).

#### Scenario: subjects_notified false without reason fails client-side

`@PRD-031 @frontend`

- **WHEN** the reporter sets `subjects_notified` to FALSE and leaves `subjects_notification_reason` blank
- **THEN** clicking submit raises an inline error on `subjects_notification_reason`
- **AND** no request is sent

#### Scenario: subjects_notified true allows blank reason

`@PRD-031 @frontend`

- **WHEN** the reporter sets `subjects_notified` to TRUE and leaves `subjects_notification_reason` blank
- **THEN** the form does not raise an error on `subjects_notification_reason`
- **AND** clicking submit issues a `POST /api/incidents` request

---

### Requirement: DPO contact block is conditional on org_has_dpo (PRD-034 client mirror)

The system SHALL render a single Section C with a toggle `org_has_dpo`. When TRUE, the controls `dpo_name` and `dpo_email` SHALL be visible and required; `controller_contact_name` / `controller_contact_email` SHALL be hidden. When FALSE, the controller contact controls SHALL be visible and required; the DPO controls SHALL be hidden. Exactly one of the two contact blocks SHALL be present in the submitted payload at any time. Implements PRD-034 (frontend mirror).

#### Scenario: org_has_dpo TRUE shows DPO contact fields as required

`@PRD-034 @frontend`

- **WHEN** the reporter sets `org_has_dpo` to TRUE
- **THEN** the inputs `dpo_name` and `dpo_email` are visible and marked required
- **AND** the inputs `controller_contact_name` and `controller_contact_email` are not in the DOM
- **AND** leaving `dpo_email` blank and clicking submit raises an inline error on `dpo_email`

#### Scenario: org_has_dpo FALSE shows controller contact fields as required

`@PRD-034 @frontend`

- **WHEN** the reporter sets `org_has_dpo` to FALSE
- **THEN** the inputs `controller_contact_name` and `controller_contact_email` are visible and marked required
- **AND** the inputs `dpo_name` and `dpo_email` are not in the DOM
- **AND** leaving `controller_contact_email` blank and clicking submit raises an inline error on `controller_contact_email`

---

### Requirement: supervisory_authority_notified = TRUE requires a non-future date (PRD-033 client mirror)

The system SHALL conditionally require `supervisory_notification_date` (ISO `YYYY-MM-DD`, ≤ today) whenever `supervisory_authority_notified = TRUE`. The date input SHALL have its `max` attribute set to today so the native date picker prevents future selection; the Zod schema SHALL also reject future dates as a defence-in-depth check. Implements PRD-033 (frontend mirror).

#### Scenario: supervisory_authority_notified TRUE without date fails client-side

`@PRD-033 @frontend`

- **WHEN** the reporter sets `supervisory_authority_notified` to TRUE and leaves `supervisory_notification_date` blank
- **THEN** clicking submit raises an inline error on `supervisory_notification_date`

#### Scenario: Future date is rejected client-side

`@PRD-033 @frontend`

- **WHEN** the reporter sets `supervisory_authority_notified` to TRUE and `supervisory_notification_date` to tomorrow
- **THEN** an inline error appears stating the date must not be in the future
- **AND** no request is sent

---

### Requirement: Backend HTTP 422 errors are surfaced field-locally

The system SHALL parse FastAPI validation envelopes of the shape `{ "detail": [ { "loc": ["body", "<field>"], "msg": "<polish>", "type": "<code>" }, ... ] }` and SHALL route each entry to React Hook Form via `setError(<field>, { type: "server", message: <msg> })`. The first server-error field SHALL receive focus. Errors whose `loc` does not match any known form field SHALL be aggregated and rendered in the page-level live region. Implements PRD-001/002/004/022/029/030/031/032/033/034 (frontend integration of backend validation).

#### Scenario: Backend rejects a missing breach_type and frontend surfaces it

`@PRD-001 @frontend`

- **WHEN** the form is submitted and the backend returns HTTP 422 with `detail` containing `{ "loc": ["body", "breach_type"], "msg": "Field required", "type": "missing" }`
- **THEN** `setError("breach_type", { type: "server", message: "Field required" })` is invoked
- **AND** the `breach_type` field renders the message inline via its `<InlineError>` element
- **AND** focus moves to the `breach_type` input

#### Scenario: Unknown server error field is surfaced in the page live region

`@PRD-001 @frontend`

- **WHEN** the backend returns HTTP 422 with a `loc` referencing a field unknown to the frontend (e.g. `loc = ["body", "computed_risk_level"]`)
- **THEN** the message is appended to the `<output role="status" aria-live="polite">` page-level live region
- **AND** the rest of the form remains in editing mode

---

### Requirement: HTTP 429 rate-limit surfaces Retry-After in Polish (PRD-GAP-FE-03)

The system SHALL, upon receiving HTTP 429 from `POST /api/incidents`, read the integer `Retry-After` response header AND SHALL surface a Polish message in the page-level live region of the form: "Zbyt wiele prób. Spróbuj ponownie za N sekund." where N is the header value. The submit button SHALL be disabled for the duration of the cooldown. Implements PRD-017 (frontend half / PRD-GAP-FE-03).

#### Scenario: 429 response disables submit and announces the cooldown

`@PRD-017 @frontend`

- **WHEN** the backend returns HTTP 429 with header `Retry-After: 47`
- **THEN** the page-level live region contains the Polish text "Zbyt wiele prób. Spróbuj ponownie za 47 sekund."
- **AND** the submit button is disabled for 47 seconds
- **AND** the form fields remain populated with the reporter's data (no reset)

---

### Requirement: WCAG 2.1 AA accessibility on the public form (PRD-024)

The system SHALL meet WCAG 2.1 Level AA on the `/report` page. Every interactive control SHALL have a programmatic label (`<label htmlFor>`, `aria-label`, or `aria-labelledby`). Every error message SHALL be linked to its field via `aria-describedby`. Visible focus indicators SHALL be present on every interactive element. Color contrast on body text SHALL be at least 4.5:1. The form SHALL be fully operable via keyboard. Each section SHALL be wrapped in `<fieldset>` + `<legend>` (or ARIA `role="group"` + `aria-labelledby`). Implements PRD-024 + NFR-003.

#### Scenario: Every input has a programmatic label

`@PRD-024 @frontend`

- **WHEN** the form is rendered and a static accessibility scan (`jest-axe`) is run against the DOM
- **THEN** zero violations of the `label` and `aria-input-field-name` rules are reported

#### Scenario: Errors are programmatically associated with their fields

`@PRD-024 @frontend`

- **WHEN** the reporter triggers a client-side validation error on `incident_summary`
- **THEN** the input has `aria-invalid="true"`
- **AND** the input has an `aria-describedby` whose value equals the `id` of the inline error element
- **AND** the inline error element has `role="alert"`

#### Scenario: Form is fully keyboard-navigable

`@PRD-024 @frontend`

- **WHEN** the reporter navigates the form using only the Tab key
- **THEN** focus moves through every interactive element in logical document order
- **AND** a visible focus indicator (outline or background change) is rendered on the focused element at each step
