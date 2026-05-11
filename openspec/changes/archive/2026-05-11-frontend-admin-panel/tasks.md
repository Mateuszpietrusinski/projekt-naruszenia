# Tasks: frontend-admin-panel

Numbered, checkbox list. Each task is scoped to under two hours.
Organised by feature/layer: routing & guards → admin-auth → shared shell
→ admin-dashboard → admin-incident-detail (sections, PATCH, audit, attachments, PDF)
→ exports → tests → wiring.

**Scope boundary:** This change touches ONLY
`frontend/src/features/admin-auth/`,
`frontend/src/features/admin-dashboard/`,
`frontend/src/features/admin-incident-detail/`,
`frontend/src/shared/api/`,
`frontend/src/shared/ui/`,
`frontend/src/shared/types/admin.ts`,
`frontend/src/routes/AppRoutes.tsx`,
`frontend/src/App.tsx`, and the `frontend/tests/` BDD subtree.
Do NOT touch `backend/`, the sibling `frontend/src/features/incident-form/`,
or any of `openspec/specs/`.

---

## Routing & guards

- [x] 1. Create `frontend/src/shared/types/admin.ts` exporting `IncidentStatus`, `RiskLevel`, `AdminId`, `AuditEventKind` Zod enums + matching TS types. Used by the three features and by `shared/ui/`.

- [x] 2. Implement `frontend/src/shared/ui/Spinner.tsx`, `Button.tsx`, `FieldError.tsx` — minimal Tailwind-styled primitives. Keyboard reachable, visible `focus-visible:ring`, ARIA-labelled.

- [x] 3. Implement `frontend/src/shared/ui/StatusBadge.tsx` — colour-by-status + text label + `aria-label`. Cover all 7 `IncidentStatus` values.

- [x] 4. Implement `frontend/src/shared/ui/RiskLevelPill.tsx` — colour-by-level + text label + `aria-label`. Cover all 4 `RiskLevel` values.

- [x] 5. Implement `frontend/src/features/admin-auth/state/AuthContext.tsx` — React Context exposing `{ accessToken, setAccessToken, refreshFailed, setRefreshFailed }`. NO storage writes. Provider component.

- [x] 6. Implement `frontend/src/features/admin-auth/components/AdminProtectedLayout.tsx` — reads `useAuth()`; renders `<Spinner />` during initial silent refresh, `<Navigate to="/admin/login">` if refresh failed, `<Outlet />` otherwise. No HOCs, no class component.

- [x] 7. Register `/admin/login` (public), `/admin` (protected layout + index dashboard), `/admin/incidents/:public_id` (protected detail) in `frontend/src/routes/AppRoutes.tsx`. Remove the comment placeholder for these routes.

---

## Auth feature (login + token lifecycle)

- [x] 8. Implement `frontend/src/features/admin-auth/schemas/loginSchema.ts` — Zod object: `email` (email validator), `password` (non-empty). Export the inferred TS type.

- [x] 9. Implement `frontend/src/features/admin-auth/api/login.ts`, `logout.ts`, `refresh.ts` — feature-local API client wrappers around `apiFetch` with the relevant endpoint paths and `credentials: "include"`. One file per endpoint.

- [x] 10. Implement `frontend/src/features/admin-auth/hooks/useAuth.ts` — composed hook returning `accessToken`, `login()`, `logout()`, `isAuthenticated`. Wraps the API calls and updates `AuthContext`.

- [x] 11. Implement `frontend/src/features/admin-auth/hooks/useAccessToken.ts` — selector hook returning the current access token (read-only).

- [x] 12. Implement `frontend/src/features/admin-auth/components/LoginForm.tsx` — React Hook Form + Zod resolver. Polish labels. Disable submit until schema is valid. Surface 401 + 429 messages inline. Localised aria-describedby on the error.

- [x] 13. Implement `frontend/src/features/admin-auth/components/LoginPage.tsx` — page-level wrapper around `<LoginForm />`. Reads `location.state.from` to recover deep links. Redirects on success.

- [x] 14. Implement `frontend/src/features/admin-auth/components/LogoutButton.tsx` — button that calls `useAuth().logout()` and navigates to `/admin/login`. Keyboard reachable.

- [x] 15. Export the public surface of `admin-auth` from `frontend/src/features/admin-auth/index.ts` (`AuthProvider`, `AdminProtectedLayout`, `LoginPage`, `LogoutButton`, `useAuth`).

---

## Shared HTTP wrapper

- [x] 16. Implement `frontend/src/shared/api/errors.ts` — tagged `ApiError` union (`validation`, `not_found`, `unauthorized`, `rate_limited`, `server_error`, `network`). Helper `mapResponseToError(res)`.

- [x] 17. Implement `frontend/src/shared/api/httpClient.ts` — `apiFetch<T>(input, init)`. Adds `Authorization: Bearer` when token is present, sets `credentials: "include"`. On 401 `token_expired`, calls refresh exactly once (re-entrancy guard via shared promise); on refresh failure or any other 401, clears auth state and emits a `redirect-to-login` event. Map errors via `mapResponseToError`.

- [x] 18. Wire `apiFetch` to read the access token from `AuthContext` via a small setter registered at app boot in `App.tsx` (no React import inside the wrapper).

---

## Shared admin shell layout

- [x] 19. Implement `frontend/src/App.tsx` updates — mount `<QueryClientProvider client={...}><AuthProvider>...</AuthProvider></QueryClientProvider>` at the top of the tree. Configure `QueryClient` with `staleTime: 30_000` and `refetchOnWindowFocus: true`.

---

## Incident list (filters, pagination, sort)

- [x] 20. Implement `frontend/src/features/admin-dashboard/types.ts` — feature-local `IncidentSummary`, `IncidentListResponse`. Reference the shared `IncidentStatus` / `RiskLevel` enums.

- [x] 21. Implement `frontend/src/features/admin-dashboard/schemas/filterSchema.ts` — Zod schema parsing `useSearchParams()` strings into a typed `ListFilter`. Reject unknown enum values.

- [x] 22. Implement `frontend/src/features/admin-dashboard/api/listIncidents.ts` — typed wrapper around `GET /api/incidents` calling `apiFetch`.

- [x] 23. Implement `frontend/src/features/admin-dashboard/hooks/useIncidentFilters.ts` — composes `useSearchParams` + `filterSchema` to produce `{ filter, pagination, setFilter, setPage }`. Round-trips through the URL.

- [x] 24. Implement `frontend/src/features/admin-dashboard/hooks/useIncidentList.ts` — `useQuery(["incidents", filter, pagination], () => listIncidents(filter, pagination))`. Stale-while-revalidate.

- [x] 25. Implement `frontend/src/features/admin-dashboard/components/IncidentFilters.tsx` — controlled inputs for status, risk_level, date range, reporter_email partial. Calls `setFilter`. Polish labels.

- [x] 26. Implement `frontend/src/features/admin-dashboard/components/IncidentTable.tsx` — table rendering rows with `<StatusBadge>`, `<RiskLevelPill>`, link to detail. "[anonimowy]" fallback for null reporter_email.

- [x] 27. Implement `frontend/src/features/admin-dashboard/components/PaginationControls.tsx` — previous / next + "X-Y z TOTAL" indicator.

- [x] 28. Implement `frontend/src/features/admin-dashboard/components/DashboardPage.tsx` — composes the above + `<LogoutButton />` + `<ExportCsvButton />`. Public via `index.ts`.

---

## Incident detail (sections + risk pill)

- [x] 29. Implement `frontend/src/features/admin-incident-detail/types.ts` — feature-local `IncidentDetail`, `AuditEvent`, `AttachmentSummary`. (Yes, this overlaps `admin-dashboard/types.ts` — by design, see `design.md` D4.)

- [x] 30. Implement `frontend/src/features/admin-incident-detail/api/getIncident.ts`, `patchIncident.ts` — typed wrappers around the two `slice-admin-review` endpoints.

- [x] 31. Implement `frontend/src/features/admin-incident-detail/hooks/useIncident.ts` — `useQuery(["incident", public_id], () => getIncident(public_id))`.

- [x] 32. Implement `frontend/src/features/admin-incident-detail/components/IncidentSections.tsx` — collapsible panels per section A through J. Polish section titles. Hide null-only sections.

- [x] 33. Implement `frontend/src/features/admin-incident-detail/components/IncidentDetailPage.tsx` — composes the header (public_id, `<StatusBadge>`, `<RiskLevelPill>`, report_date), `<IncidentSections>`, `<IncidentPatchForm>`, `<AuditTimeline>`, `<AttachmentManager>`, `<ExportPdfButton>`. Handles 404 with an empty state + link back to "/admin".

---

## PATCH form (status, notes, risk_level, supervisory)

- [x] 34. Implement `frontend/src/features/admin-incident-detail/schemas/patchSchema.ts` — Zod object with `superRefine` enforcing PRD-033 (date required + ≤ today when `supervisory_authority_notified=true`). Localised error messages.

- [x] 35. Implement `frontend/src/features/admin-incident-detail/hooks/usePatchIncident.ts` — `useMutation` calling `patchIncident`; on success invalidates `["incident", public_id]` and `["audit", public_id]`.

- [x] 36. Implement `frontend/src/features/admin-incident-detail/components/IncidentPatchForm.tsx` — React Hook Form + Zod resolver. Fields: status (select), internal_note (textarea, 2000 max counter), risk_level (select), supervisory_authority_notified (checkbox), supervisory_notification_date (date input, conditional). Submit disabled while invalid. Maps backend 422 field errors into `<FieldError>` per field.

---

## Audit timeline component

- [x] 37. Implement `frontend/src/features/admin-incident-detail/components/AuditTimeline.tsx` — DFIR-IRIS-style vertical list, oldest-first. One row per event with marker, actor label, local timestamp + ISO title, and event-type-specific payload renderer (status delta, note preview, risk pill, attachment filename, export note, IP-anonymised system-job label). NO edit / delete / PATCH affordances.

---

## Attachment upload UI

- [x] 38. Implement `frontend/src/features/admin-incident-detail/api/listAttachments.ts`, `uploadAttachment.ts`, `downloadAttachment.ts` — typed wrappers. `uploadAttachment` uses XHR for progress events (small exception to the `fetch` wrapper, documented in `design.md` D9).

- [x] 39. Implement `frontend/src/features/admin-incident-detail/hooks/useAttachments.ts` — `useQuery(["attachments", public_id], () => listAttachments(public_id))` plus a `useMutation` for upload that invalidates the key on success.

- [x] 40. Implement `frontend/src/features/admin-incident-detail/components/AttachmentDropzone.tsx` — native drag-drop + hidden file input; client-side MIME / size pre-check; progress bar; surfaces 413 / 415 / 409 messages inline from the backend.

- [x] 41. Implement `frontend/src/features/admin-incident-detail/components/AttachmentManager.tsx` — composes `<AttachmentDropzone>` and the list of existing attachments with per-row "Pobierz" download button.

---

## Export buttons (CSV register + PDF)

- [x] 42. Implement `frontend/src/features/admin-dashboard/api/exportRegister.ts` — calls `GET /api/incidents/export.csv` and returns the response `Blob` + filename parsed from `Content-Disposition`.

- [x] 43. Implement `frontend/src/features/admin-dashboard/components/ExportCsvButton.tsx` — button that calls `exportRegister`, then synthesises a `Blob`-backed `<a download>` click. Shows a spinner while in flight. Renders a toast on error.

- [x] 44. Implement `frontend/src/features/admin-incident-detail/api/exportUodoDraft.ts` — calls `GET /api/incidents/{public_id}/export-uodo-draft.pdf` and returns the response `Blob` + filename.

- [x] 45. Implement `frontend/src/features/admin-incident-detail/components/ExportPdfButton.tsx` — button that calls `exportUodoDraft`, synthesises a download. Spinner + toast.

---

## Tests (vitest + vitest-cucumber)

- [x] 46. Write `frontend/src/features/admin-auth/__tests__/loginSchema.test.ts` — assert valid input parses; assert empty email rejects; assert non-string password rejects.

- [x] 47. Write `frontend/src/features/admin-auth/__tests__/AdminProtectedLayout.test.tsx` — render with no token + refresh in flight → spinner; render with no token + refresh failed → redirect; render with token → renders `<Outlet>` content via a memory router.

- [x] 48. Write `frontend/src/features/admin-incident-detail/__tests__/patchSchema.test.ts` — assert PRD-033 rule: `notified=true && date=undefined` rejects with path `supervisory_notification_date`; `notified=true && date=tomorrow` rejects; `notified=true && date=today` accepts; `notified=false && date=undefined` accepts.

- [x] 49. Write `frontend/src/shared/api/__tests__/httpClient.test.ts` — mock global `fetch`; assert refresh-once flow (1 → 401, refresh → 200, replay → 200); assert refresh failure clears state and emits redirect event; assert PRD-027 audit (`localStorage.length === 0`, `document.cookie` clean after a mocked login).

- [x] 50. Translate PRD-007 / PRD-008 / PRD-009 / PRD-010 / PRD-011 scenarios from `specs/frontend-admin-panel.md` verbatim into `frontend/tests/bdd/features/admin_panel.feature`. Each scenario carries its `@PRD-### @frontend` tags.

- [x] 51. Implement step definitions in `frontend/tests/bdd/steps/admin_panel_steps.ts` using `@amiceli/vitest-cucumber` + `@testing-library/react` + MSW (or a hand-rolled `fetch` mock). All steps are typed (no `any`). The feature file is executed by `vitest run`.

---

## Wire into AppRoutes & final verify

- [x] 52. Verify `frontend/src/App.tsx` mounts `QueryClientProvider` outside `AuthProvider` and that `AppRoutes` renders inside both. Add a single top-level `<Toaster />` (or equivalent) for the export-button error toasts.

- [x] 53. Confirm `frontend/src/routes/AppRoutes.tsx` registers `/admin/login`, `/admin` (with nested protected layout), and `/admin/incidents/:public_id`. Delete the placeholder comment block. Imports only the public surface of each feature's `index.ts`.

- [x] 54. Run `npm run lint` from `frontend/` — fix any ESLint errors (especially `eslint-plugin-import` cross-feature import violations).

- [x] 55. Run `npm run typecheck` from `frontend/` — resolve all `tsc --noEmit` errors. No `any` outside `shared/types/external.d.ts`.

- [x] 56. Run `npm run test` from `frontend/` — all unit tests and the vitest-cucumber feature file pass.

- [x] 57. Run `npm run build` from `frontend/` — production build succeeds.
