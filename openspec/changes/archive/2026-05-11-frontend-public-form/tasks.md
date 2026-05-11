# Tasks: frontend-public-form

Numbered, checkbox list. Each task is scoped to roughly 30–90 minutes.
Organised by layer: routing/shell → schemas (Zod) → API client → form
components (Sections A–J) → conditional validation → accessibility →
submission flow + success screen → tests (vitest + vitest-cucumber) →
route wiring → precommit verify.

**Scope boundary:** this change touches ONLY `frontend/src/features/incident-form/`,
new shared primitives under `frontend/src/shared/api/` and `frontend/src/shared/ui/`,
a one-line edit to `frontend/src/routes/AppRoutes.tsx`, and one CTA addition
to `frontend/src/pages/HomePage.tsx`. It does NOT touch any backend code,
any other frontend feature, or the OpenSpec change/spec directories.

---

## Layer 1: Routing & shell

- [x] 1. Create the feature directory tree under `frontend/src/features/incident-form/`: `components/`, `hooks/`, `schemas/`, `api/`, `__tests__/`. Add an empty `index.ts` barrel that will re-export `IncidentFormPage`.

- [x] 2. Stub `frontend/src/features/incident-form/IncidentFormPage.tsx` as a function component that renders a `<main aria-labelledby="...">` with a single `<h1>Zgłoszenie naruszenia</h1>` heading and a placeholder paragraph. Wire `index.ts` to re-export it.

- [x] 3. Stub `frontend/src/features/incident-form/ConfirmationView.tsx` as a function component receiving `{ publicId: string; onReset: () => void }` props. Render the heading "Zgłoszenie przyjęte" and a placeholder for the public_id; full implementation comes in task 23.

---

## Layer 2: Schemas (Zod)

- [x] 4. Create `schemas/enums.ts` exporting `z.enum([...])` for every enum from `docs/research/schema-formularza.md` §2: `ReportType`, `ReporterRole`, `BreachType`, `BreachCause`, `DetectionSource`, `PersonCategory`, `DataCategory`, `RiskLevel`, `PotentialConsequence`. Include a typed `as const` array next to each enum so component code can iterate options without losing types.

- [x] 5. Create `schemas/consentText.ts` exporting `CONSENT_DATA_PROCESSING_TEXT` (Polish) — full information clause per `schema-formularza.md` §J, and `DECLARATION_TRUTHFULNESS_TEXT` — Polish wording for the truthfulness oath. These are frozen string constants (no template substitution).

- [x] 6. Create `schemas/IncidentReportSchema.ts` — the master Zod schema. Use `z.object({...}).strict()` (rejects unknown keys). Include every field listed in `schema-formularza.md` §1 sections B–J with the documented length/regex constraints. Use snake_case field names matching the backend Pydantic schema and the BDD spec.

- [x] 7. Add `.superRefine` to `IncidentReportSchema.ts` encoding the six conditional rules. Each `ctx.addIssue` call carries an inline comment with the PRD ID:
  - `// PRD-029` — when `report_date - incident_detected_date > 72h`, `notification_delay_reason` required (20–1000 chars).
  - `// PRD-030` — when `breach_cause === "OTHER"`, `breach_cause_detail` required (1–1000 chars).
  - `// PRD-031` — when `subjects_notified === false`, `subjects_notification_reason` required (max 1000 chars).
  - `// PRD-032` — when `reporter_anonymous === false`, `reporter_first_name`, `reporter_last_name`, `reporter_email`, `reporter_role` required and non-empty.
  - `// PRD-033` — when `supervisory_authority_notified === true`, `supervisory_notification_date` required AND ≤ today.
  - `// PRD-034` — when `org_has_dpo === true`, `dpo_name` + `dpo_email` required; when `false`, `controller_contact_name` + `controller_contact_email` required.
  Export the inferred `IncidentReportInput` type via `z.input<typeof IncidentReportSchema>`.

---

## Layer 3: API client

- [x] 8. Create `shared/api/types.ts` exporting `type HttpResult<T>` (discriminated union per design.md §D5) and `type ValidationErrorEnvelope` matching the FastAPI shape `{ detail: Array<{ loc: (string|number)[]; msg: string; type: string }> }`.

- [x] 9. Create `shared/api/httpClient.ts` — implement `httpJson<T>(url, init)` using the native `fetch`. On non-2xx, return `{ ok: false, status, body }` parsed as JSON; extract `Retry-After` as an integer when status is 429. On network failure, return `{ ok: false, status: 0, body: null }`. Add a docblock referencing PRD-017 and PRD-001.

- [x] 10. Create `shared/api/parseValidationError.ts` — function taking a `ValidationErrorEnvelope` and returning `{ fieldErrors: Record<string, string>; generalErrors: string[] }`. Strip the leading `"body"` prefix from `loc` arrays so `["body", "reporter_email"]` becomes the key `reporter_email`. Unknown `loc` shapes fall into `generalErrors`. Include 4-line doctest demonstrating shape.

- [x] 11. Create `features/incident-form/api/types.ts` exporting `type SubmitIncidentSuccess = { ok: true; public_id: string; status: "SUBMITTED"; computed_risk_level: string }` and `type SubmitIncidentFailure = { ok: false; status: number; fieldErrors: Record<string, string>; generalError?: string; retryAfterSeconds?: number }`.

- [x] 12. Create `features/incident-form/api/submitIncident.ts` — function `submitIncident(payload: IncidentReportInput): Promise<SubmitIncidentSuccess | SubmitIncidentFailure>`. POST to `/api/incidents`. On 201 return success. On 422 call `parseValidationError` and return failure with `fieldErrors`. On 429 return failure with `retryAfterSeconds`. On 500/network return failure with a generic Polish `generalError`.

---

## Layer 4: Shared UI primitives

- [x] 13. Create `shared/ui/Field.tsx` — function component wrapping `{ label, htmlFor, required, error, children, hint? }`. Renders `<div>` with `<label htmlFor>`, optional `<RequiredMarker>`, children, optional hint `<small>`, and `<InlineError id={errorId}>` when `error` is set. Wires the field via `aria-describedby={errorId}` and `aria-invalid={!!error}` through `React.cloneElement` (the child input must accept those props).

- [x] 14. Create `shared/ui/Fieldset.tsx` — function component `{ legend: string; id: string; children }` rendering `<fieldset id={id}><legend>{legend}</legend>{children}</fieldset>`. Used to wrap each section.

- [x] 15. Create `shared/ui/InlineError.tsx` — function component `{ id: string; children: ReactNode }` rendering `<p id={id} role="alert" className="...">`. Polish text comes from the schema's `message`.

- [x] 16. Create `shared/ui/RequiredMarker.tsx` — function component rendering `<span aria-label="wymagane" title="wymagane">*</span>`.

---

## Layer 5: Form components (Sections A–J)

- [x] 17. Implement `components/SectionA_Meta.tsx`: `report_type` select (three Polish-labelled options). Default `COMPLETE`. Renders inside a `<Fieldset legend="A. Identyfikacja zgłoszenia">`. No conditional logic.

- [x] 18. Implement `components/SectionB_Reporter.tsx`: `reporter_anonymous` toggle. When `false`, render `reporter_first_name`, `reporter_last_name`, `reporter_email`, `reporter_phone`, `reporter_role` — first four required (PRD-032). Use `useFormContext` from RHF to subscribe to `reporter_anonymous` and conditionally mount the identity block.

- [x] 19. Implement `components/SectionC_Organisation.tsx`: `org_name` (required), `org_regon`, `org_nip`, `org_address`, `org_has_dpo` toggle. Conditional block per PRD-034: when toggle is TRUE, render `dpo_name` + `dpo_email` + `dpo_phone`; when FALSE, render `controller_contact_name` + `controller_contact_email`.

- [x] 20. Implement `components/SectionD_Description.tsx`: `incident_occurred_date` + `incident_occurred_time`, `incident_detected_date` + `incident_detected_time`, `incident_location_system`, `incident_summary`, `incident_description`, `incident_detection_source` (select), `notification_delay_reason` (textarea, conditional per PRD-029; visible whenever `incident_detected_date` is more than 72h before today, with a Polish hint above the field). Use the documented textarea heights from `schema-formularza.md` §4 "Rozmiar textarea".

- [x] 21. Implement `components/SectionE_Category.tsx`: `breach_type` multiselect (CIA-triad, checkbox group with min 1), `breach_cause` select, `breach_cause_detail` textarea (conditional, PRD-030), `malicious_intent` boolean.

- [x] 22. Implement `components/SectionF_Data.tsx`: `affected_person_categories` multiselect, `affected_data_categories` multiselect, `special_categories_art9` boolean, `affected_persons_count_estimate` (text input accepting integer ≥ 0 or the literal Polish value "nieznana" — explicit option, never blank), `affected_records_count_estimate` (same shape), `children_involved`, `data_encrypted`, `data_pseudonymised`.

- [x] 23. Implement `components/SectionG_Risk.tsx`: `risk_level` select, `risk_justification` textarea (30–2000 chars), `potential_consequences` multiselect (min 1), `consequences_description` textarea (20–2000 chars), `subjects_notified` boolean, `subjects_notification_reason` textarea (conditional per PRD-031, visible when `subjects_notified === false`).

- [x] 24. Implement `components/SectionH_Actions.tsx`: `containment_measures` textarea (required, 20–3000 chars), `remediation_measures` textarea (optional), `communication_with_subjects` textarea (optional), `supervisory_authority_notified` boolean, `supervisory_notification_date` date input (conditional per PRD-033, visible when notified === true, with `max={today.toISOString().slice(0,10)}`).

- [x] 25. Implement `components/SectionJ_Consent.tsx`: render the Polish text constants from `schemas/consentText.ts` in `<p>` blocks. Two checkboxes wired to `consent_data_processing` and `declaration_truthfulness`. Submit button at the bottom, disabled (`disabled` attr + `aria-disabled="true"`) until both checkboxes are checked AND the form is not currently submitting.

- [x] 26. Implement `components/CopyPublicIdButton.tsx`: function component `{ value: string }`. On click, calls `navigator.clipboard.writeText(value)`. Falls back to `document.execCommand("copy")` if the clipboard API is unavailable. Announces success / failure into the page-level live region by emitting a custom event the `IncidentFormPage` consumes (or via a `useLiveRegion` hook — implementer's choice, both are fine).

---

## Layer 6: Hooks

- [x] 27. Implement `hooks/useIncidentForm.ts` — wraps `useForm<IncidentReportInput>({ resolver: zodResolver(IncidentReportSchema), mode: "onBlur", defaultValues: <empty defaults> })`. Returns the form methods plus the page mode state (`"editing" | "submitting" | "confirmed"`). The default values seed `reporter_anonymous = true` and `org_has_dpo = false` to keep first render minimal.

- [x] 28. Implement `hooks/useSubmitIncident.ts` — wraps `useMutation({ mutationFn: submitIncident, retry: false })`. On success, sets page mode to `"confirmed"` and stores the `public_id`. On `{ ok: false, status: 422 }`, calls `setError(field, { type: "server", message })` for every entry in `fieldErrors`, then `setFocus(firstField)`. On 429, exposes the `retryAfterSeconds` so the page can disable the submit button. On 500/network, exposes a Polish `generalError` for the live region.

---

## Layer 7: Page composition

- [x] 29. Wire `IncidentFormPage.tsx` end-to-end: `<FormProvider {...methods}>` wrapping the section components in declared order A → B → C → D → E → F → G → H → J, the page-level `<output role="status" aria-live="polite">` live region, and conditional rendering of `<ConfirmationView>` when page mode is `"confirmed"`. The page header includes a "Pomiń do treści" skip link (anchor to the first section) for keyboard users.

- [x] 30. Wire `ConfirmationView.tsx` end-to-end: render the heading, the `<code aria-label="numer zgłoszenia">{publicId}</code>` element, the `<CopyPublicIdButton value={publicId} />`, the Polish guidance text, and the "Złóż kolejne zgłoszenie" link that triggers `onReset()` (which clears the RHF form and switches mode back to `"editing"`).

---

## Layer 8: Tests — vitest unit

- [x] 31. Write `__tests__/IncidentReportSchema.test.ts` — one `describe` block per PRD conditional rule (PRD-029, PRD-030, PRD-031, PRD-032, PRD-033, PRD-034) plus one for the GDPR consent gate (PRD-022). Each `it` block runs the schema against a fixture payload and asserts the issue path matches the expected field name.

- [x] 32. Write `__tests__/useSubmitIncident.test.ts` — mocks `submitIncident` and asserts (a) success path sets page mode to `"confirmed"` and exposes `public_id`; (b) 422 path calls `setError` for each field and `setFocus` on the first; (c) 429 path exposes `retryAfterSeconds`; (d) 500 path exposes a Polish `generalError`.

- [x] 33. Write `__tests__/CopyPublicIdButton.test.tsx` — using `@testing-library/user-event`, asserts the clipboard call AND the live-region announcement. Mock `navigator.clipboard.writeText`.

- [x] 34. Write `__tests__/IncidentFormPage.test.tsx` — happy-path render assertions: ≥ 30 labelled inputs across sections A–J, anonymous toggle hides identity fields, DPO toggle swaps contact blocks, all `<fieldset>` + `<legend>` wrappers present. Run `axe(container)` via `jest-axe` and assert zero violations.

---

## Layer 9: Tests — vitest-cucumber BDD

- [x] 35. Translate the OpenSpec scenarios from `openspec/changes/frontend-public-form/specs/frontend-public-form/spec.md` into a feature file at `frontend/src/features/incident-form/__tests__/incident-form.feature`. Each scenario carries its `@PRD-### @frontend` tag exactly as in the spec. Cover at minimum PRD-001, PRD-002, PRD-004, PRD-005, PRD-022, PRD-024.

- [x] 36. Create the matching step file `__tests__/incident-form.feature.spec.ts` using `describeFeature` from `@amiceli/vitest-cucumber`. Use `render(<MemoryRouter><IncidentFormPage/></MemoryRouter>)` and `@testing-library/user-event`. Mock `fetch` at the module boundary so the BDD scenarios drive deterministic backend responses (201 success, 422 with sample envelope, 429 with `Retry-After`, network error).

---

## Layer 10: Wire into router and home

- [x] 37. Edit `frontend/src/routes/AppRoutes.tsx` — replace the placeholder comment `/* /report (incident-form) */` with `<Route path="/report" element={<IncidentFormPage />} />`. Import the component via `import { IncidentFormPage } from "@/features/incident-form"`. This is the ONLY router edit.

- [x] 38. Edit `frontend/src/pages/HomePage.tsx` — add a single `<Link to="/report">Zgłoś naruszenie</Link>` call-to-action so the form is reachable from the root. No other home-page content changes.

---

## Layer 11: Precommit verify

- [x] 39. Run `npm run lint` (ESLint, `eslint-plugin-import` no-cross-feature rule) — fix any cross-feature import warnings before committing.

- [x] 40. Run `npm run typecheck` (`tsc --noEmit`, strict) — resolve every type error. No `any` outside `shared/types/external.d.ts`.

- [x] 41. Run `npm run test` (vitest) — assert all new specs (unit + BDD) pass; Lighthouse / axe assertions report no violations; coverage on the new feature ≥ 80 % statements.

- [ ] 42. Run `make precommit` (or `pre-commit run --files frontend/...`) from repo root to confirm the project-wide pre-commit gate is green for the touched paths.
