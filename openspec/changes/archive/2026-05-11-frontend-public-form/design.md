# Design: frontend-public-form

## Context

The backend `slice-incident-intake` is implemented and archived under `openspec/changes/archive/2026-05-10-slice-incident-intake/`. Its contract is published at `openspec/specs/incident-intake/spec.md` — twenty-three BDD scenarios pinned with `@PRD-001..@PRD-005`, `@PRD-022`, `@PRD-017`, `@PRD-029..@PRD-032`. The endpoint shape is:

- `POST /api/incidents` — unauthenticated, multipart-free JSON body matching `schema-formularza.md` §1 (Sections B–J).
- Response 201: `{ "public_id": "AHE-2026-NNN", "status": "SUBMITTED", "computed_risk_level": "LOW" | "MEDIUM" | "HIGH" | "VERY_HIGH" }`.
- Response 422: FastAPI Pydantic envelope `{ "detail": [ { "loc": [..., "field_name"], "msg": "<polish>", "type": "<validation_code>" }, ... ] }`.
- Response 429: `{ "detail": "rate_limit_exceeded" }` with `Retry-After` header.

The frontend has a Vite + React 18 + TypeScript strict skeleton (see `frontend/package.json`) with:

- `react-hook-form` ^7.53.2 + `@hookform/resolvers` ^3.9.1 + `zod` ^3.23.8 for forms (mandated by `docs/conventions.md` §Forms).
- `@tanstack/react-query` ^5.59.20 for server state.
- `react-router-dom` ^6.28.0 with `AppRoutes` already reserving `/report` in a comment block.
- `vitest` + `@testing-library/react` + `@amiceli/vitest-cucumber` for tests.
- Empty `features/`, `shared/api/`, `shared/ui/`, `shared/types/` directories — we are scaffolding the first feature.

The feature lives at `frontend/src/features/incident-form/` (kebab-case per `docs/conventions.md` §Naming). Polish UI strings, English identifiers (NFR-004 + Conventions).

## Goals / Non-Goals

**Goals:**

- A single-page, sectioned (A–J) accessible breach-report form mounted at `/report`.
- Zod schema as single source of truth for client-side validation, mirroring the backend's conditional rules (PRD-029/030/031/032/033/034).
- Field-level surfacing of backend HTTP 422 errors via React Hook Form `setError`.
- Confirmation view that fights the `benchmarks.md` "po wysłaniu cisza" anti-pattern by displaying `public_id` prominently with a copy-to-clipboard control and an `aria-live` confirmation announcement.
- WCAG 2.1 AA compliance (PRD-024 + NFR-003): labels, focus management, `aria-describedby`, ≥ 4.5:1 contrast.
- Tests: vitest unit tests per validator + one `vitest-cucumber` `.feature` file translating PRD scenarios into executable BDD.

**Non-Goals:**

- Multi-step wizard. Out for v1 (Decision §D6).
- Draft persistence (localStorage or backend). Out for v1.
- Self-assessment pre-screen (ICO pattern). Out for v1.
- Attachments at intake. Owned by `slice-attachments`; not invoked from the public form.
- OpenAPI-typescript codegen. Manual Zod mirror for v1 (Open Question §OQ1).
- Any backend, kernel, or composition-root change.
- Any admin-panel route. `frontend-admin-panel` is a sibling concurrent change.

## Decisions

### D1 — Route placement and guards

- Mount the feature at `/report` via a single line in `frontend/src/routes/AppRoutes.tsx`.
- **No route guard.** PRD-001 requires the form to be HTTP-accessible without login; an unauthenticated user must reach it. There is no `<RequireAuth>` wrapper. The route is rendered eagerly (no lazy split for v1 — the bundle is small; lazy loading can be layered later).
- The page component lives at `features/incident-form/IncidentFormPage.tsx` and is re-exported through the feature's `index.ts` barrel (so route imports stay shallow: `import { IncidentFormPage } from "@/features/incident-form"`).

**Alternative considered:** mounting under `pages/ReportPage.tsx` and treating the form as a "library" feature. Rejected: `docs/architecture.md` §Frontend says `pages/` is route-level composition with no logic — a page-component that *is* the form would push business code into `pages/`. Better to keep the page as a thin re-export from the feature.

### D2 — Component decomposition

The feature is composed of:

```
IncidentFormPage           ─ top-level page (RHF FormProvider, mutation hook, view switcher)
 ├── SectionA_Meta         ─ report_type select; auto-filled report_date display (read-only)
 ├── SectionB_Reporter     ─ reporter_anonymous toggle + conditional contact fields
 ├── SectionC_Organisation ─ org_name/REGON/NIP/address + org_has_dpo conditional block
 ├── SectionD_Description  ─ dates, times, location, summary, description, detection source,
 │                           notification_delay_reason (conditional)
 ├── SectionE_Category     ─ breach_type multiselect, breach_cause select, malicious_intent
 │                           toggle, breach_cause_detail (conditional)
 ├── SectionF_Data         ─ affected_* multiselects + counts + booleans
 ├── SectionG_Risk         ─ risk_level select, justification, consequences, subjects_notified
 │                           + reason (conditional)
 ├── SectionH_Actions      ─ containment / remediation / communication, supervisory_*
 │                           (conditional)
 └── SectionJ_Consent      ─ consent + declaration checkboxes; submit button
```

`ConfirmationView` is rendered when the mutation succeeds; it sits in the same feature directory and receives the returned `public_id` as a prop.

Every section component is a function component (no class components — `conventions.md` §TypeScript). No HOCs (same rule). Shared primitives — `Field`, `Fieldset`, `InlineError`, `RequiredMarker` — live in `shared/ui/` so the admin-panel feature can reuse them later.

### D3 — State management

- **Form state:** React Hook Form via `useForm({ resolver: zodResolver(IncidentReportSchema), mode: "onBlur" })`. `mode: "onBlur"` (not `"onChange"`) keeps the form snappy and avoids screen-reader chatter on every keystroke (PRD-024 / WCAG 2.1 AA).
- **Server state:** TanStack Query `useMutation` wrapping `submitIncident(payload)`. Retry disabled (`retry: false`) — see Decision §D4.
- **UI mode:** local `useState` switch between `"editing" | "submitting" | "confirmed"`. No global store. No URL state (we explicitly do not encode form values in query params — leakage risk for sensitive Section D/E/F content).

### D4 — Validation strategy

The Zod schema mirrors the backend Pydantic schema (`backend/src/naruszenia/slices/incident_intake/adapters/driving/schemas.py`). Mirroring rules:

1. **Required fields** match the backend's `... = Field(...)` declarations.
2. **Lengths / regexes** match `schema-formularza.md` §1 (e.g. `incident_summary` 20–300 chars, `incident_description` 50–4000 chars, `org_regon` `^\d{9}(\d{5})?$`).
3. **Enums** are mirrored as `z.enum([...])` in `schemas/enums.ts` — identical string values to the backend `StrEnum`.
4. **Conditional rules** (PRD-029–034) live in a single `.superRefine` block at the bottom of the schema. Each rule maps to one `ctx.addIssue` call with `path: [<field_name>]` so RHF's `formState.errors[field_name]` is populated.

The schema does NOT call out to the network — it is pure data validation. The submit handler runs Zod first; if Zod passes, the request fires; on HTTP 422 we re-distribute backend errors into RHF via `setError(field, { type: "server", message })`. Field names must align: the Zod schema and the backend Pydantic model both use snake_case (the conventions document permits this — Pydantic models are HTTP-boundary schemas, allowed to subclass `BaseModel`; the frontend Zod schema follows the same wire shape).

**Alternative considered:** generate types via `openapi-typescript` against the FastAPI OpenAPI JSON. Rejected for v1 because (a) the OpenAPI generation step is not yet wired into CI; (b) `openapi-typescript` emits TypeScript types, not Zod validators — we would still need a hand-written Zod schema. Flagged as Open Question §OQ1.

### D5 — Networking — typed fetch wrapper

A single `httpClient.ts` in `shared/api/` exports `httpJson<T>(url, init)` returning a discriminated union:

```ts
type HttpResult<T> =
  | { ok: true; status: number; data: T }
  | { ok: false; status: number; body: unknown; retryAfterSeconds?: number };
```

The feature's `submitIncident.ts` wraps `httpJson` and post-processes the body. On status 422 it parses the FastAPI validation envelope via `parseValidationError` (lifted to `shared/api/` so admin-panel can reuse it), producing `Record<string, string>` keyed by field name. On status 429 it pulls `Retry-After` (seconds, integer). On status 500 / network failure it returns a single `generalError`.

This module is the only place that knows about HTTP. The feature components never see `fetch` directly. Conventions §State says "server state: TanStack Query — never hand-rolled useEffect + fetch" — `useSubmitIncident` is the TanStack Query mutation hook that wraps `submitIncident`.

### D6 — Single-page sectioned layout vs. multi-step wizard

`schema-formularza.md` §4 mentions both: "Wizard wielostronicowy (sekcje A–J) z paskiem postępu" AND `<fieldset>` + `<legend>` for each section. We pick the single-page sectioned approach for v1 because:

1. The form is bounded (50+ fields, ~6 KB of schema). A modern desktop user fills it in ~15 minutes — chunking adds navigation overhead without big UX wins.
2. A wizard requires per-step validation gates, a state machine for the step pointer, and persistence of partial state (otherwise back-button resets the form). Each adds complexity disproportionate to v1 value.
3. `<fieldset>` + `<legend>` already give screen-reader users sectional navigation; combined with `id`-anchor jump-links, keyboard users can move section-to-section.
4. The CNIL "save and stage" pattern is an explicit out-of-scope (proposal §Out of Scope), and a wizard without save would replicate the ICO anti-pattern.

Multi-step pagination is a candidate for a future change once we have user feedback.

### D7 — Home page CTA

We add one `<Link to="/report">` on `HomePage.tsx` so the form is reachable from the root. Otherwise the home page (currently a placeholder) provides no entry point and the only way to reach `/report` would be a direct URL — fine for a smoke test but not for diploma-demo usability.

### D8 — Accessibility approach (PRD-024 / NFR-003)

1. **Labels:** every input has a visible `<label htmlFor={id}>`. The shared `Field` primitive enforces this — passing `label` is required, no escape hatch.
2. **Error association:** when a field has an error, `aria-invalid="true"` is set AND `aria-describedby={errorId}` points at the `<InlineError id={errorId}>` element.
3. **Required indicator:** `<RequiredMarker>` renders a visible `*` AND an `aria-label="wymagane"` so assistive tech announces it.
4. **Fieldsets:** each section is wrapped in `<Fieldset legend="...">` so screen readers announce the section name when entering.
5. **Focus management:** on submit failure (Zod issues OR backend 422), the `useSubmitIncident` hook receives an `onError` callback that calls `setFocus(firstErrorField)` from RHF. This satisfies PRD-GAP-FE-01.
6. **Live region:** the page has one `<output role="status" aria-live="polite">` element used for non-form messages (rate-limit countdown, network failure retry hint, copy-to-clipboard confirmation).
7. **Contrast:** Tailwind palette is restricted to combinations that produce ≥ 4.5:1 contrast on body text and ≥ 3:1 on large text. The design tokens are added to `tailwind.config.js` (existing file).
8. **Keyboard:** all interactive elements are native HTML controls (`<input>`, `<select>`, `<textarea>`, `<button>`). Custom widgets are explicitly avoided.

Manual axe-core run is part of the test suite (Tailwind classes are picked up at build time, so axe runs against the rendered DOM via `jest-axe`).

### D9 — Error handling matrix

| Trigger | UI reaction |
|---|---|
| Zod validation failure on submit | RHF surfaces inline errors; focus moves to first invalid field. |
| HTTP 422 from backend | Each `detail[].loc` is mapped to the matching field; `setError(field, {type:"server", message})` is called; focus moves to first server-error field. |
| HTTP 429 (rate-limited) | `<output role="status">` shows Polish text "Zbyt wiele prób — spróbuj ponownie za N sekund." where N is from `Retry-After`. Submit button is disabled for N seconds. |
| HTTP 500 / network error | `<output role="status">` shows Polish text "Wystąpił błąd serwera. Spróbuj ponownie." plus a retry button that re-fires the mutation. |
| Success (HTTP 201) | `setMode("confirmed")` swaps in `<ConfirmationView publicId={...}>`. |

### D10 — Success state (anti-pattern fix)

`ConfirmationView` renders:

1. A success heading "Zgłoszenie przyjęte" with `role="status"`.
2. The `public_id` in a large, monospace font in a `<code aria-label="numer zgłoszenia">AHE-2026-042</code>` element.
3. `<CopyPublicIdButton value={publicId}>` — clicks `navigator.clipboard.writeText(publicId)`, announces "Numer zgłoszenia skopiowany" via the live region (PRD-GAP-FE-02).
4. Polish guidance: "Zapisz numer zgłoszenia. Będzie wymagany przy uzupełnieniach (zgłoszenie uzupełniające art. 33 ust. 4 RODO)."
5. A `<Link to="/report">` "Złóż kolejne zgłoszenie" — clicking it resets the page back to `editing` mode with a fresh form.

This directly addresses `benchmarks.md` Anti-pattern §1 "po wysłaniu cisza".

### D11 — Field naming and case

Wire-level field names use snake_case (matching backend Pydantic and `schema-formularza.md`). Inside React/TS code, RHF infers types from the Zod schema, so component code stays in the same snake_case namespace as the wire. Zod schema is the boundary; no separate camelCase ⇄ snake_case mapper is introduced (extra complexity, no benefit).

### D12 — Schema generation strategy (current vs future)

- **Now (v1):** the Zod schema is hand-written and reviewed against the backend Pydantic schema during code review. A unit test asserts that every enum value in the Zod schema appears in the spec's documented enum tables (so a backend addition that adds a new enum value flags up in CI).
- **Future:** when `openapi-typescript` is added to the build, we will generate `shared/types/openapi.ts` from the FastAPI `openapi.json`. The Zod schema will be regenerated via `zod-from-openapi` or kept as a hand-written "view" on top of the generated types. Tracked as Open Question §OQ1.

## Risks / Trade-offs

- **[Risk] Zod schema drifts from backend Pydantic schema.** → Mitigation: a vitest test compares every enum value against a frozen fixture exported from `schemas/enums.ts`; a CI failure forces an explicit review of the diff. Long-term: §OQ1 (openapi-typescript).
- **[Risk] Backend 422 field names don't match RHF field names.** → Mitigation: `parseValidationError` is unit-tested against the actual envelope shape; if `loc` is `["body", "reporter_email"]` we strip the leading `"body"` so the path is exactly `reporter_email`. Documented in `parseValidationError.ts` doctest.
- **[Risk] Conditional logic in Zod is hard to keep in sync as PRDs evolve.** → Mitigation: each `.superRefine` branch has an inline comment referencing the PRD ID (`// PRD-030: breach_cause=OTHER requires breach_cause_detail`). A unit test exists per PRD branch.
- **[Risk] Single-page form is too long; users abandon.** → Mitigation accepted for v1; multi-step wizard tracked as future work. Section anchors in the page provide quick navigation.
- **[Risk] `navigator.clipboard.writeText` fails on insecure contexts (HTTP) or older Safari.** → Mitigation: fall back to selecting the `<code>` element's content with `document.getSelection()` and showing a Polish hint to press Ctrl+C / Cmd+C. The live region announces both paths.
- **[Trade-off] Manual Zod mirror requires double-maintenance.** → Accepted for v1. Future codegen will eliminate it.
- **[Trade-off] No draft persistence.** → Accepted; users who close the tab lose their work. Documented in the confirmation page hint.

## Migration Plan

- This is the first frontend feature beyond the home/404 placeholder; there is nothing to migrate.
- Deployment: the route mount in `AppRoutes.tsx` is the only "switch" — once that line lands, `/report` becomes live. No environment flag is needed.
- Rollback: revert the route mount; the feature directory can stay (dead code) until removed cleanly.
- No database, no backend, no auth changes.

## Open Questions

- **OQ1 — When do we cut over to `openapi-typescript` / `zod-from-openapi`?** Proposal: do it as a stand-alone follow-up change after `frontend-admin-panel` lands, when we have two features both consuming the API and the double-maintenance cost crosses the threshold.
- **OQ2 — Polish copy review.** The legal text for `consent_data_processing` (Section J) needs review by Mateusz Pietrusiński against the AHE thesis advisor's expectations. The text fixture (`schemas/consentText.ts`) is the single edit point.
- **OQ3 — Should the form display the backend `computed_risk_level` on the confirmation view?** The intake response includes it (per `openspec/specs/incident-intake/spec.md` Scenarios 13, 14). For v1 we hide it — the reporter does not need to see the system's risk classification; that is admin-only. If user research disagrees, we can surface it later.

## OWASP / Threat Notes (frontend-relevant subset)

| OWASP Top 10 (2021) | Risk | Mitigation in this feature |
|---|---|---|
| A03 — Injection | Reporter pastes HTML / script tags into a textarea | The form sends JSON; React escapes all output; backend stores raw text — no `dangerouslySetInnerHTML` is used anywhere in this feature. |
| A04 — Insecure Design | Form sends fields the backend doesn't expect, allowing mass-assignment | The Zod schema rejects unknown keys (`.strict()`); the request body is built from the validated schema output only. |
| A05 — Security Misconfiguration | CORS denies the request in production | The frontend is served from the same origin as the API in production (per `docs/architecture.md` env-gated CORS); no CORS preflight is expected. |
| A07 — Identification & Authentication Failures | Token leakage | This feature is unauthenticated. It does NOT read or store any token. The shared `httpClient` does not attach any `Authorization` header for `/api/incidents`. |
| A10 — SSRF | n/a (frontend) | n/a |
