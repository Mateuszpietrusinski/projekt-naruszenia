# Proposal: frontend-admin-panel

## Why

The backend slices `slice-auth`, `slice-admin-review`, `slice-attachments`,
`slice-audit-log` and `slice-export` are implemented and archived, but the
Data Protection Officer has no UI to actually use them. The PRD requires a
single DPO-facing surface for triage, classification, internal-register
review, attachment management, and UODO-draft export. Without this frontend
feature the project cannot satisfy PRD-007 through PRD-015, PRD-019,
PRD-026, PRD-027 or PRD-033 end-to-end.

The benchmarks bundle (`docs/research/benchmarks.md`) singles out the
**3-role list-detail-triage** pattern shared by OneTrust Incident Manager
and RSA Archer CIBR (§5a) as the industry standard for breach-response
consoles, and the **DFIR-IRIS evidence-chain timeline** (§6a) as the
canonical pattern for displaying immutable audit history. The same
document calls out the UODO/ICO/CNIL anti-pattern *"Brak podglądu statusu
po wysłaniu"* (§Anti-patterns §1) — once a reporter submits there is no
status feedback. The admin panel must therefore make status, risk and
audit timeline first-class, visible artefacts on the detail page.

The legal contract is `regulacje.md §4` — the Art. 33 ust. 5 internal
register obligation. Every register element (circumstances, impact,
remediation, decision rationale, UODO reference) is already stored by
`slice-admin-review`; this frontend exposes them in a single inspectable
view and lets the DPO trigger the CSV and PDF exports from
`slice-export` without dropping to curl.

This change is read-only on the backend specs: it consumes the JSON,
cookie and binary contracts defined in `slice-auth`, `slice-admin-review`,
`slice-attachments`, `slice-audit-log` and `slice-export` — it does not
modify them.

## PRDs Covered

- **PRD-007** — Admin login form posts to `/api/auth/login`; access token kept in memory; refresh handled via httpOnly cookie set by `slice-auth`.
- **PRD-008** — Admin dashboard renders a paginated, filterable list of incidents from `GET /api/incidents` with status / risk-level / date-range / reporter-email filters and limit-offset pagination.
- **PRD-009** — Incident detail page renders all sections A–J plus the `audit_timeline` array returned by `GET /api/incidents/{public_id}`.
- **PRD-010** — Status-change PATCH form drives `PATCH /api/incidents/{public_id}` with `status`; UI surfaces the new value immediately and the new `STATUS_CHANGED` audit event appears in the timeline.
- **PRD-011** — Internal-note textarea (≤ 2000 chars) posts via the same PATCH endpoint as `internal_note`; the resulting `NOTE_ADDED` audit event renders inline.
- **PRD-012** — Detail page shows the stored `risk_level` as a colour-coded pill (LOW / MEDIUM / HIGH / VERY_HIGH); admin can override via the PATCH form (writes `RISK_LEVEL_SET` audit event).
- **PRD-013** — Attachment manager component handles drag-drop upload to `POST /api/incidents/{public_id}/attachments`, lists existing attachments, surfaces MIME / size validation errors, and downloads via the typed fetch wrapper.
- **PRD-014** — Dashboard exposes a *"Export register (CSV)"* button that triggers `GET /api/incidents/export.csv` and streams the file to the browser.
- **PRD-015** — Detail page exposes a *"Export UODO draft (PDF)"* button that triggers `GET /api/incidents/{public_id}/export-uodo-draft.pdf`.
- **PRD-019** — The detail page renders the audit timeline read-only (no edit affordances) using the data returned by `GET /api/incidents/{public_id}/audit`.
- **PRD-026** — Logout calls `POST /api/auth/logout`, clears the in-memory access token, evicts the react-query cache, and redirects to `/admin/login`.
- **PRD-027** — The frontend NEVER stores the refresh token in `localStorage`, `sessionStorage`, IndexedDB, or any reachable JavaScript memory. The refresh token only lives in the browser's httpOnly cookie set by the backend; the frontend simply enables `credentials: "include"` on auth-route requests.
- **PRD-033** — The PATCH form makes `supervisory_notification_date` required (and ≤ today) whenever `supervisory_authority_notified` is checked; Zod validator mirrors the backend rule and rejects the submit before the network round-trip.

## What Changes

**Three feature slices under `frontend/src/features/`:**

| Feature | Routes owned | Backend specs consumed |
|---|---|---|
| `admin-auth` | `/admin/login` (public) | `slice-auth` |
| `admin-dashboard` | `/admin` (protected) | `slice-admin-review` (list), `slice-export` (CSV) |
| `admin-incident-detail` | `/admin/incidents/:public_id` (protected) | `slice-admin-review` (detail+PATCH+audit), `slice-attachments` (upload/list/download), `slice-audit-log` (timeline display), `slice-export` (PDF) |

**Cross-cutting:**

- A typed fetch wrapper in `frontend/src/shared/api/` that transparently refreshes the access token once on 401 and redirects to `/admin/login` on refresh failure.
- A React Router v6 nested protected layout (`AdminProtectedLayout`) that calls a small `AuthContext` to gate `/admin/*` routes.
- Status-badge and risk-level-pill primitives in `frontend/src/shared/ui/` so the same visual language is reused across dashboard list rows and the detail page header.
- A DFIR-IRIS-style vertical timeline component in `frontend/src/shared/ui/AuditTimeline.tsx` rendered from the audit-event projections returned by `slice-admin-review` and `slice-audit-log`.

**Forms:** all forms use React Hook Form + Zod resolver. Two forms:

1. Login form — email + password.
2. Detail PATCH form — `status`, `internal_note`, `risk_level`, `supervisory_authority_notified`, `supervisory_notification_date` (the conditional PRD-033 rule lives in the Zod schema via `superRefine`).

## In Scope

- `/admin/login` page, login form, error surface, redirect-after-login.
- `/admin` dashboard: paginated list, filter panel (status, risk_level, date range, reporter email partial), URL-query-string-driven filter state, status / risk-level visual primitives, "Export CSV" button.
- `/admin/incidents/:public_id` detail page: full A–J section render, PATCH form, audit timeline, attachment upload + list + download, "Export UODO draft" button.
- In-memory access-token storage + httpOnly-cookie refresh; refresh-once-on-401 logic; logout that revokes server-side and clears client-side state.
- Polish UI copy for all labels, errors, and helptext (NFR-004); English code identifiers (CLAUDE.md).
- Keyboard-only navigation on every interactive element; visible focus rings; status badges that distinguish by both colour and text label.
- Vitest unit tests for: protected-route guard, refresh-once flow in the fetch wrapper, Zod conditional supervisory-date validator.
- Vitest-cucumber BDD tests translating PRD-007 / PRD-008 / PRD-009 / PRD-010 / PRD-011 scenarios into executable `.feature` specs (CLAUDE.md non-negotiable #3).
- Wiring of the three feature route blocks into `frontend/src/routes/AppRoutes.tsx`.

## Out of Scope

- The public breach-report form (`/report`) — owned by the sibling change `frontend-public-form`.
- Generating TypeScript types from OpenAPI (`openapi-typescript`) — planned for a later wiring change; this change hand-models the response shapes per feature.
- WCAG 2.1 AA formal certification on the admin panel — PRD-024 only mandates AA on the public form; the admin panel follows good practice (keyboard, focus, contrast) but is not in scope for the AA test.
- A multi-role permission model (analyst, manager, approver) — backend exposes a single `admin` role; the UI honours that and does not introduce role-based widget toggling.
- Real-time updates (WebSocket / SSE) for new incidents — out of scope; pages use react-query `refetchOnWindowFocus` and a manual refresh button.
- Cursor-based pagination — backend exposes offset / limit (`slice-admin-review` Design Q5); the UI follows.
- ENISA risk-score *re-computation* widget — backend endpoint `POST /api/incidents/{public_id}/compute-risk` is planned for the future `risk-assessment` slice (PRD-012 advisory). This change only *displays* the stored `risk_level` and lets the admin override it via PATCH.
- Hidden-attachment soft-delete UI (PRD-036) — backend exposes `is_hidden` PATCH but no PRD entry mandates a UI toggle; deferred.

## PRD Gaps Identified

The following frontend requirements are implied by the consumed backend
contracts and the citations in this proposal but lack a dedicated PRD
entry. Flagged for `prd-keeper` to file:

- **PRD-GAP-FA-01** — The admin panel MUST clear the in-memory access token whenever a refresh attempt returns 401, then navigate to `/admin/login`. Implied by PRD-007 + PRD-026 but not separately stated.
- **PRD-GAP-FA-02** — Filter state on `/admin` MUST round-trip through the URL query string (e.g. `?status=IN_REVIEW&risk_level=HIGH&page=2`) so the admin can share a triage view with a colleague. Implied by PRD-008's filter list + the "shareability" pattern from `benchmarks.md` §5a but not explicit.
- **PRD-GAP-FA-03** — Status badges on the dashboard list and detail header MUST distinguish each `IncidentStatus` value by **both** colour and short text label, so colour-blind users still get the signal. Inspired by `benchmarks.md` anti-pattern §1 ("po wysłaniu cisza") + WCAG 1.4.1, but no PRD.
- **PRD-GAP-FA-04** — The detail page MUST render the audit timeline *oldest-first* (as `slice-admin-review` returns it) using the DFIR-IRIS-style vertical layout from `benchmarks.md` §6a. Implied by PRD-009 + PRD-019 + PRD-020 but no PRD pins the visual.

## Affected Files

### New files under `frontend/src/features/admin-auth/`

```
frontend/src/features/admin-auth/index.ts
frontend/src/features/admin-auth/api/login.ts
frontend/src/features/admin-auth/api/logout.ts
frontend/src/features/admin-auth/api/refresh.ts
frontend/src/features/admin-auth/components/LoginPage.tsx
frontend/src/features/admin-auth/components/LoginForm.tsx
frontend/src/features/admin-auth/components/LogoutButton.tsx
frontend/src/features/admin-auth/components/AdminProtectedLayout.tsx
frontend/src/features/admin-auth/hooks/useAuth.ts
frontend/src/features/admin-auth/hooks/useAccessToken.ts
frontend/src/features/admin-auth/schemas/loginSchema.ts
frontend/src/features/admin-auth/state/AuthContext.tsx
```

### New files under `frontend/src/features/admin-dashboard/`

```
frontend/src/features/admin-dashboard/index.ts
frontend/src/features/admin-dashboard/api/listIncidents.ts
frontend/src/features/admin-dashboard/api/exportRegister.ts
frontend/src/features/admin-dashboard/components/DashboardPage.tsx
frontend/src/features/admin-dashboard/components/IncidentTable.tsx
frontend/src/features/admin-dashboard/components/IncidentFilters.tsx
frontend/src/features/admin-dashboard/components/PaginationControls.tsx
frontend/src/features/admin-dashboard/components/ExportCsvButton.tsx
frontend/src/features/admin-dashboard/hooks/useIncidentList.ts
frontend/src/features/admin-dashboard/hooks/useIncidentFilters.ts
frontend/src/features/admin-dashboard/schemas/filterSchema.ts
frontend/src/features/admin-dashboard/types.ts
```

### New files under `frontend/src/features/admin-incident-detail/`

```
frontend/src/features/admin-incident-detail/index.ts
frontend/src/features/admin-incident-detail/api/getIncident.ts
frontend/src/features/admin-incident-detail/api/patchIncident.ts
frontend/src/features/admin-incident-detail/api/listAttachments.ts
frontend/src/features/admin-incident-detail/api/uploadAttachment.ts
frontend/src/features/admin-incident-detail/api/downloadAttachment.ts
frontend/src/features/admin-incident-detail/api/exportUodoDraft.ts
frontend/src/features/admin-incident-detail/components/IncidentDetailPage.tsx
frontend/src/features/admin-incident-detail/components/IncidentSections.tsx
frontend/src/features/admin-incident-detail/components/IncidentPatchForm.tsx
frontend/src/features/admin-incident-detail/components/AuditTimeline.tsx
frontend/src/features/admin-incident-detail/components/AttachmentManager.tsx
frontend/src/features/admin-incident-detail/components/AttachmentDropzone.tsx
frontend/src/features/admin-incident-detail/components/ExportPdfButton.tsx
frontend/src/features/admin-incident-detail/hooks/useIncident.ts
frontend/src/features/admin-incident-detail/hooks/usePatchIncident.ts
frontend/src/features/admin-incident-detail/hooks/useAttachments.ts
frontend/src/features/admin-incident-detail/schemas/patchSchema.ts
frontend/src/features/admin-incident-detail/types.ts
```

### New files under `frontend/src/shared/`

```
frontend/src/shared/api/httpClient.ts
frontend/src/shared/api/errors.ts
frontend/src/shared/ui/StatusBadge.tsx
frontend/src/shared/ui/RiskLevelPill.tsx
frontend/src/shared/ui/Button.tsx
frontend/src/shared/ui/FieldError.tsx
frontend/src/shared/ui/Spinner.tsx
```

### Modified files

```
frontend/src/routes/AppRoutes.tsx           (add /admin/* routes and protected layout)
frontend/src/App.tsx                        (mount QueryClientProvider + AuthProvider)
frontend/package.json                       (no new deps planned; verify versions)
```

### New test files

```
frontend/src/features/admin-auth/__tests__/AdminProtectedLayout.test.tsx
frontend/src/features/admin-auth/__tests__/loginSchema.test.ts
frontend/src/features/admin-incident-detail/__tests__/patchSchema.test.ts
frontend/src/shared/api/__tests__/httpClient.test.ts
frontend/tests/bdd/features/admin_panel.feature
frontend/tests/bdd/steps/admin_panel_steps.ts
```
