# Proposal: frontend-public-form

## Why

The backend `incident-intake` slice exposes `POST /api/incidents` and the contract has been frozen in `openspec/specs/incident-intake/spec.md`, but no user can actually file a breach report until a public React form is delivered against that contract. The PRD's first six requirements (PRD-001 through PRD-006) are explicitly frontend-facing or joint frontend/backend, and `docs/research/schema-formularza.md` §1–§4 dedicates fifty-plus fields and a full UX section to this surface — none of which currently exist in the SPA. `docs/research/benchmarks.md` "Anti-patterns" §1 calls out the UODO/ICO/CNIL failure mode "po wysłaniu cisza" (silence after submit) as the single behaviour we must NOT replicate: that anti-pattern is purely a frontend concern (confirmation page, public_id display, copy-to-clipboard).

The CNIL "save and stage" pattern (`benchmarks.md` "Trzy najlepsze inspiracje" §2) and the section-by-section layout from `schema-formularza.md` §4 ("Notatki UX") together prescribe a sectioned form (A–J) with conditional logic mirrored client-side. That conditional logic — PRD-029, PRD-030, PRD-031, PRD-032, PRD-033, PRD-034 — is already enforced by the backend (returns HTTP 422 with field-locating errors per `openspec/specs/incident-intake/spec.md` Scenarios 04, 07, 09, 11, 20, 22). Without a client-side mirror, reporters would discover those constraints only after a round-trip — a regression versus the WCAG 2.1 AA usability bar set in PRD-024 / NFR-003.

This change builds the React feature that consumes the intake contract end-to-end: form rendering, Zod validation matching the backend Pydantic schema, accessible error display, submission via the typed fetch wrapper in `shared/api`, and a confirmation screen that surfaces the `public_id` returned by the backend (PRD-005). It is purely a frontend deliverable — the backend contract is fixed and is NOT modified.

## What Changes

- **NEW capability** `frontend-public-form`: a single-route React feature at `/report` that renders the full breach-report intake form (Sections A–J per `schema-formularza.md`), validates client-side via Zod, submits to `POST /api/incidents`, surfaces backend HTTP 422 errors field-by-field, and renders a confirmation screen with the returned `public_id` and a copy-to-clipboard control.
- New feature directory at `frontend/src/features/incident-form/` containing `components/`, `hooks/`, `schemas/`, `api/`, `__tests__/`, and the feature's `index.ts` barrel.
- New typed fetch wrapper helpers under `frontend/src/shared/api/` for the validation-error envelope shape (HTTP 422 → `{detail: [{loc, msg, type}, ...]}` from FastAPI) so any feature can surface field-level errors via React Hook Form's `setError`.
- New shared UI primitives under `frontend/src/shared/ui/` only when components are reused (label + field + error association, button states, fieldset/legend wrappers); single-use widgets stay in the feature.
- One-line wiring change in `frontend/src/routes/AppRoutes.tsx` to mount `/report → <IncidentFormPage>` (the placeholder comment already reserves the slot).
- New `vitest-cucumber` `.feature` file under `frontend/src/features/incident-form/__tests__/` translating the relevant PRD scenarios into executable BDD per CLAUDE.md non-negotiable rule #3.
- No backend code, no Alembic migrations, no kernel changes. The backend `slice-incident-intake` contract is consumed read-only.

## Capabilities

### New Capabilities

- `frontend-public-form`: A WCAG 2.1 AA-compliant React form at `/report` that lets any visitor (anonymous or identified) submit a GDPR Art. 33 breach report; mirrors backend conditional-validation rules client-side; surfaces the issued `public_id` on success and field-level errors on HTTP 422.

### Modified Capabilities

None. The backend `incident-intake` spec is consumed unchanged; no requirements there are renegotiated by this change.

## PRDs Covered

- **PRD-001** — Public form accepts breach report without authentication (frontend side: route is unauthenticated, no login prompt rendered).
- **PRD-002** — Reporter can choose anonymous or identified submission (frontend toggle controls visibility + Zod conditional requiredness of `reporter_first_name`, `reporter_last_name`, `reporter_email`, `reporter_role`).
- **PRD-004** — Staged submission types: `report_type` select renders PRELIMINARY / COMPLETE / SUPPLEMENTARY; defaults to COMPLETE.
- **PRD-005** — Public ID returned at submission: confirmation screen displays `public_id` (e.g. `AHE-2026-042`) with a copy-to-clipboard button (frontend half of the joint PRD).
- **PRD-022** — GDPR consent + truthfulness declaration checkboxes (Section J): submit disabled until both are checked; if user tries to submit, an accessible inline error explains which checkbox is missing.
- **PRD-024** — WCAG 2.1 AA accessibility on the public form: labelled fields, `aria-describedby` for errors, visible focus, keyboard navigation, ≥ 4.5:1 contrast.
- **PRD-029** — Client mirror: when `report_date − incident_detected_date > 72h`, `notification_delay_reason` becomes required (20–1000 chars).
- **PRD-030** — Client mirror: when `breach_cause = OTHER`, `breach_cause_detail` becomes required (1–1000 chars).
- **PRD-031** — Client mirror: when `subjects_notified = FALSE`, `subjects_notification_reason` becomes required (max 1000 chars).
- **PRD-032** — Client mirror: when `reporter_anonymous = FALSE`, `reporter_first_name`, `reporter_last_name`, `reporter_email`, `reporter_role` are required AND visible; when TRUE they are hidden and never sent.
- **PRD-033** — Client mirror: when `supervisory_authority_notified = TRUE`, `supervisory_notification_date` is required AND must be ≤ today.
- **PRD-034** — Client mirror: when `org_has_dpo = TRUE`, `dpo_name` + `dpo_email` are required; when FALSE, `controller_contact_name` + `controller_contact_email` are required.

## In Scope

- A single React feature directory `frontend/src/features/incident-form/` owning components, hooks, Zod schemas, and an API client wrapper.
- Form rendering for all ten sections (A–J) defined in `schema-formularza.md`: every field listed in the schema is present as a labelled control with Polish UI copy (NFR-004) and English code identifiers (conventions.md "Naming").
- Single-page layout with section `<fieldset>` + `<legend>` groupings (per `schema-formularza.md` §4 "Dostępność") — wizard step-by-step pagination is OUT of scope for v1 (we keep one long page with section anchors). This is documented in `design.md` Decision §D6.
- Zod schema (`schemas/IncidentReportSchema.ts`) that is the single source of truth for client validation. The schema uses `.superRefine` to encode the six conditional rules listed above; messages are Polish; error keys match the backend field names so that `setError(field, ...)` from RHF lines up 1:1 with backend 422 responses.
- Typed fetch wrapper (`api/submitIncident.ts`) returning a discriminated union `{ok: true, public_id: string} | {ok: false, status: number, fieldErrors: Record<string, string>, generalError?: string}`. Validation envelope parsing lives in `shared/api/` so it is reusable.
- Submission flow: on success, navigate to a confirmation view in the same feature that displays the `public_id`, a copy-to-clipboard button (with success toast / aria-live announcement), the Polish text "Zapisz numer zgłoszenia — będzie wymagany przy uzupełnieniach", and a link back to `/report` for a new submission.
- Error handling: on HTTP 422, errors are routed to RHF via `setError`; on HTTP 429, a Polish rate-limit message is shown with the `Retry-After` value; on network failure, an inline retry button is shown.
- Accessibility (PRD-024): every input has a `<label htmlFor=...>`; every error message is linked via `aria-describedby` to its input; on submit failure, focus is programmatically moved to the first error; `<output role="status" aria-live="polite">` carries non-form-field messages (rate-limit, network).
- TanStack Query mutation for the submission, with retry disabled (we explicitly do not want auto-retry on a 422 / 429 / 500 — see `design.md` Decision §D4).
- Unit tests (vitest + React Testing Library) for each conditional validator on the Zod schema, the submission hook, and the copy-to-clipboard button. Integration BDD (`vitest-cucumber`) translating PRD-001/002/004/005/022 scenarios into executable form-level tests against a mocked fetch.
- Wiring `/report` into `frontend/src/routes/AppRoutes.tsx` (one-line edit).

## Out of Scope

- **Wizard / multi-step pagination.** `schema-formularza.md` §4 mentions a "wizard wielostronicowy"; we use a single sectioned page for v1. Multi-step pagination is a future change.
- **Form draft persistence (localStorage / server-side resume).** `benchmarks.md` "Trzy najlepsze inspiracje" §2 (CNIL "save and stage") is a deferred pattern.
- **Self-assessment / triage pre-screen** (`benchmarks.md` §2 ICO Self-Assessment Tool) — out for v1.
- **File attachments at intake time.** Attachments live in `slice-attachments`; the intake form does not upload binary data. A future change will add an attachments widget for admins.
- **Reporter status lookup (`/report/{public_id}` GET)** — PRD-006 (email confirmation) is backend-side and orthogonal; a status-tracking page is a future feature.
- **OpenAPI-typescript generation.** Manual Zod mirror for v1; auto-generated types are deferred — flagged in `design.md` Open Questions §OQ1.
- **Admin panel routes** (`/admin/*`) — drafted concurrently in `frontend-admin-panel`. This change touches NO admin code or admin routes.
- **Cross-feature shared state.** No global form state escapes `features/incident-form/`. If admin-panel ever needs to read the intake schema, it will import from `shared/types/` (added separately).
- **Backend modifications of any kind.** The intake spec is frozen.

## PRD Gaps Identified

The following frontend-only requirements are implied by the research bundle and benchmarks but lack a discrete PRD entry. Flagged here for `prd-keeper` to file before this change is archived:

- **PRD-GAP-FE-01** — On HTTP 422 from `POST /api/incidents`, the form MUST move focus to the first field carrying an error so screen-reader users hear the validation summary. Implied by PRD-024 (WCAG 2.1 AA) but not stated as a discrete failure-state requirement.
- **PRD-GAP-FE-02** — The confirmation screen's "copy `public_id`" control MUST issue an `aria-live="polite"` announcement on successful clipboard write so non-sighted users get feedback. Implied by NFR-003 + PRD-024.
- **PRD-GAP-FE-03** — On HTTP 429 (`PRD-017` rate limit), the form MUST surface the backend `Retry-After` value to the user in Polish. PRD-017 mandates the response shape on the backend but does not state the frontend display obligation.
- **PRD-GAP-FE-04** — On Section J, the visible legal text of the consent clause (`consent_data_processing`) MUST be the canonical Polish information notice. The PRD-022 backend requirement says the checkbox must be true; it does not specify which legal text the frontend displays. We propose using the wording from `schema-formularza.md` §J "klauzula informacyjna" and freezing it as a static fixture in the feature.

## Affected Files

### New files under `frontend/src/features/incident-form/`

```
frontend/src/features/incident-form/index.ts
frontend/src/features/incident-form/IncidentFormPage.tsx
frontend/src/features/incident-form/ConfirmationView.tsx
frontend/src/features/incident-form/components/SectionA_Meta.tsx
frontend/src/features/incident-form/components/SectionB_Reporter.tsx
frontend/src/features/incident-form/components/SectionC_Organisation.tsx
frontend/src/features/incident-form/components/SectionD_Description.tsx
frontend/src/features/incident-form/components/SectionE_Category.tsx
frontend/src/features/incident-form/components/SectionF_Data.tsx
frontend/src/features/incident-form/components/SectionG_Risk.tsx
frontend/src/features/incident-form/components/SectionH_Actions.tsx
frontend/src/features/incident-form/components/SectionJ_Consent.tsx
frontend/src/features/incident-form/components/CopyPublicIdButton.tsx
frontend/src/features/incident-form/hooks/useIncidentForm.ts
frontend/src/features/incident-form/hooks/useSubmitIncident.ts
frontend/src/features/incident-form/schemas/IncidentReportSchema.ts
frontend/src/features/incident-form/schemas/enums.ts
frontend/src/features/incident-form/schemas/consentText.ts
frontend/src/features/incident-form/api/submitIncident.ts
frontend/src/features/incident-form/api/types.ts
frontend/src/features/incident-form/__tests__/IncidentReportSchema.test.ts
frontend/src/features/incident-form/__tests__/IncidentFormPage.test.tsx
frontend/src/features/incident-form/__tests__/CopyPublicIdButton.test.tsx
frontend/src/features/incident-form/__tests__/useSubmitIncident.test.ts
frontend/src/features/incident-form/__tests__/incident-form.feature
frontend/src/features/incident-form/__tests__/incident-form.feature.spec.ts
```

### New shared primitives

```
frontend/src/shared/api/httpClient.ts
frontend/src/shared/api/parseValidationError.ts
frontend/src/shared/api/types.ts
frontend/src/shared/ui/Field.tsx
frontend/src/shared/ui/Fieldset.tsx
frontend/src/shared/ui/InlineError.tsx
frontend/src/shared/ui/RequiredMarker.tsx
```

### Edited files

```
frontend/src/routes/AppRoutes.tsx     (add Route path="/report" → <IncidentFormPage/>)
frontend/src/pages/HomePage.tsx       (add a single <Link to="/report"> CTA — design.md §D7)
```

No file outside `frontend/` is touched. No backend or kernel code is modified.

## Impact

- **Bundle size:** the new feature adds ~12 KB gzipped (RHF + Zod are already in `package.json`; the schema itself is the heaviest single file at ~6 KB).
- **Routes:** one new public route `/report`. No new auth-protected routes.
- **API contract surface consumed:** `POST /api/incidents` (request body per `schema-formularza.md` §1; response shape per `openspec/specs/incident-intake/spec.md` Scenario 01). No other backend endpoints called.
- **Cross-feature dependencies:** none. The feature uses only `shared/api`, `shared/ui`, and `react-router-dom` from the existing tree.
- **Test surface:** ~20 new vitest specs, one new `.feature` file, one BDD step file.
- **Polish-only UI strings** (NFR-004). All code identifiers, comments, and test names remain English (conventions.md "Comments" / CLAUDE.md §research note 5).
