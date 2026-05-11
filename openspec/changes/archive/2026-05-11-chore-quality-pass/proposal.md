# Proposal: chore-quality-pass

## Why

A four-agent gap analysis (public-journey · admin-journey · compliance-surfaces · product/PRD view) cross-validated ten quality gaps in the now-feature-complete MVP. Each one is either a direct GDPR Art. 33/34 audit exposure, a security incident waiting to happen, a silent state divergence between code and the published spec, or a trust-breaking UX failure for the DPO. None require new product features — they are gaps between what was promised in the PRD / `openspec/specs/` and what the current code actually does. Closing them in one bundled change preserves the "demo-ready" status of the MVP before the diploma deadline (2026-06-24) without re-opening any feature slices.

The change is explicitly a *chore*: it adds NO new user-facing capability. Every modified requirement either tightens an existing one or replaces a behaviour that diverges from the published spec.

## What Changes

- **P1.1 — Symmetric conditional validation on the backend intake.** Backend `_validate_business_rules` will reject the same combinations the frontend Zod schema rejects: `supervisory_authority_notified=TRUE && supervisory_notification_date == NULL || > today` (PRD-033) and the `org_has_dpo` mutual-exclusion (PRD-034). Currently only frontend-enforced.
- **P1.2 — Structural HTTP 422 envelope for business rules.** Domain `IncidentValidationError` subclasses now produce FastAPI-shaped `{"detail":[{"loc":[...], "msg":"...", "type":"..."}]}` responses so the frontend `parseValidationError` can route messages to the offending field via React Hook Form.
- **P1.3 — Login endpoint rate-limit (PRD-018).** Add the missing `@limiter.limit("5/minute")` decorator on `POST /api/auth/login` and wire `app.state.limiter` in development too, not only production.
- **P1.4 — Optimistic concurrency on incident PATCH.** Add a `version` column to `incident`; `PATCH /api/incidents/{public_id}` accepts `If-Match: <version>` and returns 409 Conflict on mismatch; the frontend `<IncidentPatchForm>` surfaces a diff-with-confirm flow.
- **P1.5 — Retention preserves audit trail.** The retention scheduler currently DELETEs from both `audit_event` and `incident`. Per Art. 33 ust. 5 RODO the register must outlive the personal data: change retention to null the personal-data columns on `incident` and KEEP `audit_event` rows. Adds one `ARCHIVAL_PERSONAL_DATA_ERASED` audit event per purged incident.
- **P1.6 — `ATTACHMENT_DOWNLOADED` event_type fix.** `download_attachment.py` currently writes `event_type=INCIDENT_UPDATED` with `payload.kind="ATTACHMENT_DOWNLOADED"`. Promote the kind to a first-class `event_type` value so auditors can `WHERE event_type='ATTACHMENT_DOWNLOADED'`. Same correction for any other slice that buries the type in `payload.kind`.
- **P1.7 — CSV-injection escape on register export.** `csv_projection.py` prefixes any cell starting with `=`, `+`, `-`, `@`, `\t`, `\r` with a single quote per OWASP "CSV Injection" guidance.
- **P1.8 — `attachments.feature` BDD coverage.** Add the missing feature file under `backend/tests/bdd/features/attachments.feature` covering PRD-013 (admin upload + MIME spoof + size cap + filename traversal) and PRD-036 (soft-hide + un-hide audit), translating the scenarios already declared in `openspec/specs/attachments/spec.md`.
- **P1.9 — Rate limit on export endpoints.** `@limiter.limit("30/minute")` on `GET /api/incidents/export.csv` and `GET /api/incidents/{public_id}/export-uodo-draft.pdf` — admin-authenticated but still per-IP to bound bulk-exfil.
- **P1.10 — Logout / refresh-once race.** `apiFetch` already-inflight 401 path must check a `loggingOut` latch BEFORE writing the refreshed token to context; logout sets the latch first, then calls `/api/auth/logout`, then clears the query cache. Frontend invariant: once `logout()` is called, no subsequent request can repopulate `accessToken`.

No removals. No breaking PRD-level behaviour for end users — every change tightens an existing requirement or makes a previously frontend-only check authoritative server-side.

## Capabilities

### New Capabilities

None. This change does not introduce a new capability — it modifies existing ones.

### Modified Capabilities

- `incident-intake` — P1.1 + P1.2 (backend symmetric validation + structural 422 envelope).
- `auth` — P1.3 (login rate-limit) + P1.10 backend half of logout (revocation already exists; tighten ordering guarantees).
- `admin-review` — P1.4 (optimistic concurrency `version` column + 409 on mismatch).
- `audit-log` — P1.5 (retention preserves audit rows; null only personal-data columns) + P1.6 (first-class `event_type` for attachment download).
- `attachments` — P1.6 (event_type fix on download) + P1.8 (BDD feature file added; this surfaces as updated traceability not new requirements).
- `export` — P1.7 (CSV injection escape) + P1.9 (rate limit).
- `frontend-admin-panel` — P1.4 frontend half (409 conflict UI) + P1.10 frontend logout-latch invariant.

## Impact

### Code
- `backend/src/naruszenia/slices/incident_intake/application/use_cases/submit_incident.py` — add two new business-rule branches + corresponding `IncidentValidationError` subclasses.
- `backend/src/naruszenia/slices/incident_intake/adapters/driving/http.py` — replace `HTTPException(detail=str(exc))` with `HTTPException(detail=[{"loc":[...], "msg":exc.msg, "type":exc.code}])`.
- `backend/src/naruszenia/slices/auth/adapters/driving/http.py` — add `@limiter.limit` decorator on `login_endpoint`.
- `backend/src/naruszenia/app/composition.py` — register `app.state.limiter` in development too.
- `backend/src/naruszenia/slices/admin_review/` — new `If-Match` parsing, `IncidentVersionConflict` exception, `incident.version` column read/increment.
- `backend/src/naruszenia/slices/audit_log/application/use_cases/anonymise_old_ips.py` — already correct.
- New `backend/src/naruszenia/slices/audit_log/application/use_cases/enforce_retention.py` — replace existing retention path's `DELETE FROM audit_event` with personal-data-only nulling.
- `backend/src/naruszenia/slices/attachments/application/use_cases/download_attachment.py` — write `event_type=ATTACHMENT_DOWNLOADED`.
- `backend/src/naruszenia/slices/export/domain/csv_projection.py` — formula-prefix escape helper.
- `backend/src/naruszenia/slices/export/adapters/driving/http.py` — `@limiter.limit("30/minute")` on both export routes.
- `frontend/src/shared/api/apiFetch.ts` — `loggingOut` latch gating the refresh-replay path.
- `frontend/src/features/admin-auth/hooks/useAuth.ts` — set/clear the latch around `logout()`.
- `frontend/src/features/admin-incident-detail/components/IncidentPatchForm.tsx` — 409 Conflict surface with "your edit · server's edit · keep mine / use server's" pick.

### Database
- One Alembic migration: add `incident.version INTEGER NOT NULL DEFAULT 1` + index unchanged.
- Same migration: add `ARCHIVAL_PERSONAL_DATA_ERASED` to the `AuditEventType` enum check constraint.

### Tests (new)
- BDD: `backend/tests/bdd/features/attachments.feature` (new, ~10 scenarios).
- BDD: scenarios added to `auth.feature`, `admin-review.feature`, `audit-log.feature`, `export.feature`, `incident-intake.feature` for each P1 fix.
- Frontend: scenarios added to `admin_panel.feature` for 409 Conflict UI + logout-race.
- Unit: optimistic-concurrency retry test; CSV-injection escape test; backend 422 envelope shape test.

### Dependencies
None. No new npm or pip packages.

### Backwards compatibility
- The 422 envelope change is a wire-format change that the existing frontend already expects (so it's only the backend catching up). Direct API consumers using the old `{"detail":"..."}` shape would break; we have none in production.
- The `incident.version` column defaults to `1` for existing rows; PATCH without `If-Match` falls back to non-strict mode for one release cycle (deprecation warning logged) before becoming required.
