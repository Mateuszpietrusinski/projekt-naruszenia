# Design: frontend-admin-panel

## Context

The frontend skeleton at `frontend/src/` already has React 18, Vite,
TypeScript strict, React Router v6, React Hook Form 7, Zod 3,
`@tanstack/react-query` 5, Tailwind 3, Vitest 2, and
`@amiceli/vitest-cucumber` 5 installed (`frontend/package.json`). The
admin panel uses every one of those — no new runtime dependency is
required.

The backend contracts are frozen in `openspec/specs/auth/spec.md`,
`openspec/specs/admin-review/spec.md`, `openspec/specs/attachments/spec.md`,
`openspec/specs/audit-log/spec.md`, and the export spec archived under
`openspec/changes/archive/2026-05-11-slice-export/specs/export.md`.

Architectural rules from `docs/architecture.md` § "Frontend":
features may import from `shared/`, NOT from each other; route-level
composition happens in `routes/AppRoutes.tsx` and `pages/`; ESLint +
`eslint-plugin-import` enforce this.

The user-facing language is Polish (NFR-004); code, comments, props,
and types are English (CLAUDE.md).

## Goals / Non-Goals

**Goals:**

- Implement a usable DPO console satisfying PRD-007/008/009/010/011/012/013/014/015/019/026/027/033 end-to-end against the live backend.
- Honour the vertical-slice isolation rule: `admin-auth`, `admin-dashboard`, and `admin-incident-detail` MUST NOT import each other.
- Make the access token unreachable from JavaScript that did not actively read it; keep refresh tokens out of `localStorage` and out of any JS-accessible store.
- Mirror every backend validator that is enforceable client-side in Zod so the UX surfaces errors immediately (PRD-033 supervisory date is the load-bearing example).
- Match `benchmarks.md` §5a (list+detail+triage from OneTrust IM / RSA Archer) and §6a (DFIR-IRIS timeline) for the UI gestalt.

**Non-Goals:**

- WCAG 2.1 AA conformance test on admin routes (PRD-024 applies only to the public form).
- Real-time push of new incidents to the dashboard.
- An OpenAPI-typed client — feature-local response types are hand-modelled in this change.
- A global state library (Redux/Zustand/Jotai) — react-query covers server state, `useState`/`useReducer` cover local state, a tiny `AuthContext` covers the in-memory access token.

## Decisions

### D1: Route layout and protection (PRD-007, PRD-026)

Three routes, two of them protected by a single nested-layout guard:

```
<Route path="/admin/login" element={<LoginPage />} />               (public)
<Route path="/admin" element={<AdminProtectedLayout />}>            (protected layout)
  <Route index element={<DashboardPage />} />
  <Route path="incidents/:public_id" element={<IncidentDetailPage />} />
</Route>
```

`AdminProtectedLayout` reads `useAuth()`. If `accessToken === null` AND
the initial refresh attempt has already resolved as failed, it renders
`<Navigate to="/admin/login" state={{ from: location }} replace />`.
While the initial refresh is in flight it renders a `<Spinner />`
(prevents flicker on hard refresh). Successful auth renders
`<Outlet />`.

Alternatives considered: an HOC `withAuth`. Rejected per
`docs/conventions.md` §Frontend ("No HOCs for code reuse — use hooks").

### D2: Token lifecycle (PRD-007, PRD-026, PRD-027)

Access token lives in `AuthContext` (React Context + `useState`), in
memory only. NEVER persisted. NEVER written to `localStorage`,
`sessionStorage`, `IndexedDB`, or `document.cookie` (browser would
strip-then-store anyway, but the explicit ban is documented for
maintainers).

Refresh token is set by `slice-auth` as `Set-Cookie: refresh_token=…;
HttpOnly; SameSite=Strict; Secure; Path=/api/auth`. The frontend cannot
read it (`HttpOnly`) and SHOULD NOT try. Every auth-route request from
the frontend uses `fetch(..., { credentials: "include" })` so the
browser attaches the cookie automatically.

On app boot, `AuthProvider` issues one `POST /api/auth/refresh` to
attempt silent re-login. If 200, it stores the returned `access_token`
in memory and renders children. If 401, it sets a `refreshFailed` flag
so the protected layout redirects.

On `POST /api/auth/login` success, the access token goes into the
`AuthContext` and the cookie is set by the backend.

On `POST /api/auth/logout`, the frontend:
1. Calls the endpoint (revokes server-side refresh — PRD-026).
2. Clears the in-memory `accessToken`.
3. Calls `queryClient.clear()` to evict cached responses.
4. Navigates to `/admin/login`.

PRD-027 compliance is an audit-test in `frontend/src/shared/api/__tests__/httpClient.test.ts` that asserts `localStorage.length === 0` and `document.cookie` does not contain `refresh_token` after a successful login mock.

### D3: HTTP client and refresh-once flow (PRD-007 + PRD-026)

`frontend/src/shared/api/httpClient.ts` exposes a single typed `apiFetch<T>(input, init)` wrapper that:

1. Reads the current access token from `AuthContext` (via a setter
   passed at app boot — context is module-singleton).
2. Adds `Authorization: Bearer <token>` (when present) and
   `credentials: "include"`.
3. On `401 token_expired` (and only that body), calls the refresh
   endpoint *once*, swaps the new token in, and replays the original
   request.
4. On any other 401 — or on a 401 from the refresh call itself —
   clears the auth state and triggers redirect-to-login via a small
   event-emitter pattern (no React import inside the wrapper).
5. Maps 4xx/5xx responses to a tagged `ApiError` union
   (`{ kind: "validation"; fieldErrors }`, `{ kind: "not_found" }`,
   `{ kind: "rate_limited"; retryAfter }`, etc.) so callers don't
   stringify-and-grep.

A re-entrancy guard prevents a refresh-storm: while a refresh is in
flight all concurrent 401s wait on the same promise.

Alternatives considered: axios with interceptors. Rejected — `fetch` is
fine here and avoids a 13kB dependency we'd need to put through
Context7 in `/add-dep`.

### D4: Cross-feature types — duplicate, do not share (`docs/architecture.md` §Dependency rules)

Each of `admin-auth`, `admin-dashboard`, and `admin-incident-detail` declares
its own `types.ts` with the response shapes it needs. `IncidentSummary` is
declared in `admin-dashboard/types.ts`; a *different* (and richer)
`IncidentDetail` is declared in `admin-incident-detail/types.ts`. The
overlap is intentional: per CLAUDE.md ("Different 'kinds' are different
configurations of the same composed object, not subclasses") and per
the slice-isolation rule, accepting a small DRY cost is preferable to
introducing a `shared/types/admin.ts` that re-couples three features
through a shared header. If, in the future, three or more features
genuinely need the same type, it MAY be hoisted to `shared/types/`.

Truly cross-cutting types (`AdminId`, `IncidentStatus`, `RiskLevel`,
`AuditEventKind`) DO live in `frontend/src/shared/types/admin.ts`
because they are also referenced by `shared/ui/StatusBadge.tsx` and
`shared/ui/RiskLevelPill.tsx` — and `shared/ui/` may NOT import from
features.

### D5: Filter / pagination state — URL query string is the source of truth (PRD-008, PRD-GAP-FA-02)

`/admin?status=IN_REVIEW&risk_level=HIGH&date_from=2026-05-01&date_to=2026-05-31&reporter_email=alice&limit=20&offset=0`

`useIncidentFilters()` parses `useSearchParams()` into a typed
`ListFilter` (Zod-validated). The react-query key is
`["incidents", filter, pagination]` so changing any filter trips a
fresh fetch with stale-while-revalidate. Page jumps just push a new
query string — no internal state to sync.

Two wins: triage views are shareable (copy URL to colleague) and
react-query's cache is naturally per-filter without bespoke key
construction.

Alternatives considered: keep filters in component state and store the
last view in `localStorage`. Rejected — fails the shareability test
and adds storage-state to the threat model.

### D6: PATCH form Zod schema mirrors backend conditional invariants (PRD-033, slice-admin-review Scenario 16/17)

`patchSchema.ts`:

```ts
const PatchSchema = z.object({
  status: IncidentStatusEnum.optional(),
  internal_note: z.string().max(2000).optional(),
  risk_level: RiskLevelEnum.optional(),
  supervisory_authority_notified: z.boolean().optional(),
  supervisory_notification_date: z.coerce.date().optional(),
}).superRefine((data, ctx) => {
  if (data.supervisory_authority_notified === true) {
    if (!data.supervisory_notification_date) {
      ctx.addIssue({
        code: "custom",
        path: ["supervisory_notification_date"],
        message: "Wymagane, gdy zgłoszenie do UODO jest zaznaczone.",
      });
    } else if (data.supervisory_notification_date > new Date()) {
      ctx.addIssue({
        code: "custom",
        path: ["supervisory_notification_date"],
        message: "Data nie może być w przyszłości.",
      });
    }
  }
});
```

A unit test in `patchSchema.test.ts` asserts this matches the
`slice-admin-review` Scenario 16/17 expectations.

The form re-disables the submit button as long as the schema is
invalid; the `disabled` attribute provides the click-blocking and the
field error renders via `<FieldError />` with `aria-describedby`.

### D7: Audit timeline rendering (PRD-009, PRD-019, PRD-GAP-FA-04, benchmarks.md §6a)

`<AuditTimeline events={detail.audit_timeline} />` renders a vertical
DFIR-IRIS-style list:

- One row per event, oldest-first (the backend already sorts this way
  per `slice-admin-review` Scenario 12).
- Left: a circular marker keyed by `event_type` (status change = blue,
  note = grey, attachment = green, login = neutral, risk-set = amber).
- Middle: bold `event_type`, then a localised actor label
  (`actor_id` → admin display name if available, otherwise the
  short UUID prefix) and timestamp in the user's local timezone with
  the ISO-8601 string as the `title` attribute.
- Right: an event-specific payload renderer:
  - `STATUS_CHANGED` → `oldStatus → newStatus`
  - `NOTE_ADDED` → first 200 chars of the note text (full text on
    click — accordion-style)
  - `RISK_LEVEL_SET` → `<RiskLevelPill>` for the new value
  - `ATTACHMENT_UPLOADED` / `ATTACHMENT_DOWNLOADED` → filename
  - `EXPORT_CSV` / `EXPORT_UODO_DRAFT` → row count or public_id
  - `IP_ANONYMISED` → "IP anonimizowane (job systemowy)"

No edit buttons. No delete buttons. No PATCH affordance. The component
is read-only per PRD-019 + PRD-020.

### D8: Status badge + risk-level pill (PRD-GAP-FA-03, benchmarks.md anti-pattern §1)

`<StatusBadge status={...} />` and `<RiskLevelPill level={...} />`
live in `shared/ui/`. Each renders **colour and text label** so colour
alone never carries information (WCAG 1.4.1 in spirit, even though
the AA test does not apply here).

Status colour map: SUBMITTED = neutral grey, IN_REVIEW = blue,
PENDING_INFO = amber, ESCALATED_UODO = red, CLOSED_NO_BREACH = green,
CLOSED_RESOLVED = green, ARCHIVED = slate.

Risk colour map: LOW = green, MEDIUM = amber, HIGH = orange,
VERY_HIGH = red.

The "po wysłaniu cisza" anti-pattern is closed by these primitives
appearing on (a) every dashboard list row, (b) the detail page header,
and (c) every relevant audit timeline entry.

### D9: Attachment upload UX (PRD-013, slice-attachments contract)

`<AttachmentDropzone />` uses native HTML drag-drop + a hidden
`<input type="file">` (no `react-dropzone` dep — Context7 not needed,
no new package). On `drop` or `change`:

1. Client-side pre-check on MIME and size; immediate field error if
   over 10 MB or wrong type (mirrors `slice-attachments` Scenarios 3,
   4, 14 but is purely advisory).
2. POST as `multipart/form-data` via the typed wrapper, with a
   `useState`-tracked upload progress (XHR is needed for upload
   progress — small ergonomic exception to the otherwise `fetch`-based
   wrapper; only used for this one call).
3. On 4xx, surface the backend's error message directly (the backend
   already returns user-friendly text per Scenarios 3, 4, 14).
4. On 201, invalidate the `["attachments", public_id]` query so the
   list refreshes.

`<AttachmentManager />` lists attachments with per-row download button
that calls `GET /api/incidents/{public_id}/attachments/{id}/download`
and triggers a `Blob`-backed `<a download>` click.

### D10: CSV and PDF export buttons (PRD-014, PRD-015)

Both buttons trigger a download by calling the typed wrapper, reading
the response body as a `Blob`, and synthesising an `<a>` with `href` =
`URL.createObjectURL(blob)` and `download` attribute. The filename is
parsed from the `Content-Disposition` header (`incident-register-<ts>.csv`
and `uodo-draft-AHE-YYYY-NNN.pdf` — both already set by `slice-export`).

The CSV button lives on the dashboard (`<ExportCsvButton />` in
`admin-dashboard`). The PDF button lives on the detail page
(`<ExportPdfButton />` in `admin-incident-detail`). Both buttons show a
spinner while the request is in flight and surface a toast on error.

### D11: Accessibility floor

Even though formal AA conformance is out of scope (PRD-024 restricts
it to the public form):

- Every interactive element is reachable by `Tab` in DOM order; no
  custom `tabIndex` greater than 0.
- Focus rings are visible (Tailwind's `focus-visible:ring` utility,
  never `outline: none` without a replacement).
- Form labels are explicit `<label htmlFor>`, not placeholder-as-label.
- Error messages are linked via `aria-describedby` (the `<FieldError>`
  primitive owns this).
- Status badges expose `aria-label` so screen readers read the status
  even when the colour swatch is the visual carrier.

### D12: Test layers

| Layer | Tool | Files |
|---|---|---|
| Schema unit | Vitest | `admin-auth/__tests__/loginSchema.test.ts`, `admin-incident-detail/__tests__/patchSchema.test.ts` |
| Guard unit | Vitest + RTL | `admin-auth/__tests__/AdminProtectedLayout.test.tsx` |
| HTTP client | Vitest + `vi.fn()` global `fetch` mock | `shared/api/__tests__/httpClient.test.ts` |
| BDD acceptance | `@amiceli/vitest-cucumber` | `frontend/tests/bdd/features/admin_panel.feature` + `steps.ts` |

The BDD feature file translates the PRD-007/008/009/010/011 scenarios
exactly once (CLAUDE.md non-negotiable #3); other PRDs (012/013/014/015/019/026/027/033) are covered indirectly through the components those scenarios drive.

## Risks / Trade-offs

- **[Risk]** `slice-auth` does not rotate the refresh token on `/refresh`
  (Scenario 5: "the refresh cookie remains unchanged"). A stolen refresh
  cookie therefore stays valid for up to 7 days. → **Mitigation:** the
  refresh cookie is `HttpOnly + SameSite=Strict + Secure + Path=/api/auth`;
  the frontend cannot leak it through XSS into a non-`/api/auth` path; the
  CSP enforced by `slice-kernel` blocks third-party JS. Accepted for v1.
- **[Risk]** Storing the access token in React Context means a memory dump
  (devtools "React") exposes it. → **Mitigation:** the token is short-lived
  (15 min — `slice-auth`), and the project's threat model (small org DPO
  console, single user per browser) does not include attacker-with-devtools.
- **[Risk]** Duplicating types across the three features can drift. →
  **Mitigation:** the `IncidentStatus`/`RiskLevel`/`AdminId`/`AuditEventKind`
  primitives DO live in `shared/types/admin.ts`, so the enums never drift.
  The richer projections (`IncidentSummary`, `IncidentDetail`) are
  feature-local and a CI test (proposed for the eventual
  `openapi-typescript` wiring change) will validate them against the
  backend's OpenAPI document.
- **[Risk]** The PRD-033 conditional validator lives in two places
  (frontend Zod + backend Pydantic). Drift between them is possible. →
  **Mitigation:** `patchSchema.test.ts` references the same Scenario 16/17
  fixture data; if either side changes, the test breaks. Acceptance test
  via vitest-cucumber retests against a mock backend that mirrors the spec.
- **[Trade-off]** Offset pagination (D5) makes "page drift" possible if a
  new incident lands between page loads. Accepted per
  `slice-admin-review` Design Q5 — the dataset is small (12-month
  retention, single org).
- **[Trade-off]** The attachment dropzone uses XHR for upload progress,
  which is an exception to the otherwise `fetch`-based wrapper. Accepted
  — `fetch` does not expose upload progress and the user expectation for
  multi-MB files is a progress bar.

## Migration Plan

This is a net-new feature. No data migration. Steps:

1. Land the three feature directories + `shared/api/` + `shared/ui/`
   additions in one PR per the task checklist.
2. Wire `AppRoutes.tsx` and `App.tsx` (mounts `QueryClientProvider` and
   `AuthProvider`).
3. `npm run lint && npm run typecheck && npm run test && npm run build`.
4. Manual smoke against `make up` backend: log in, list incidents,
   filter, change status, add note, upload attachment, export CSV,
   export PDF, log out.
5. Composition-level change (`frontend-admin-panel-composition` —
   future) wires generated OpenAPI types in place of the hand-modelled
   ones. Out of scope here.

Rollback: revert the merge commit. No backend state changes.

## Open Questions

- **OQ-1:** Should the dashboard "Export CSV" button trigger the
  export in a new tab (preserve the current filters URL) or in the
  same tab (browser then navigates back to the dashboard after the
  download)? Current decision: same tab via `Blob` + synthesised
  `<a download>` so the user does not lose the filtered view. Confirm
  with usability test in week 5.
- **OQ-2:** The login page currently posts to `/api/auth/login`. After
  a successful login should the redirect target be the saved
  `location.state.from` (deep-link recovery, e.g. you clicked an email
  link to a specific incident) or `/admin` (default dashboard)?
  Current decision: `state.from?.pathname ?? "/admin"`. Confirm.
- **OQ-3:** When the audit timeline is very long (> 100 events on an
  incident with many attachments + notes), should the detail page
  paginate it client-side? Current decision: no — render all of them
  with a CSS `max-height + overflow-y: auto` container; revisit if
  performance complaints arrive.
