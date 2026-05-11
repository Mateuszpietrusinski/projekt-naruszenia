# Tasks: chore-quality-pass

Tasks are grouped by P1 number so a single P1 can be reverted via `git revert` of one commit block. Within each P1, tasks are ordered backend → frontend → tests.

## P1.1 — Backend symmetric supervisory + DPO validation (PRD-033 + PRD-034)

- [x] 1. Add two `IncidentValidationError` subclasses in `backend/src/naruszenia/slices/incident_intake/domain/exceptions.py`: `SupervisoryDateRequired`, `SupervisoryDateFuture`. Each carries `loc: tuple[str, ...]` and `code: str` attributes that the HTTP layer maps to the FastAPI envelope.
- [x] 2. Add two more `IncidentValidationError` subclasses: `DpoContactRequired`, `ControllerContactRequired`. Same shape.
- [x] 3. Extend `_validate_business_rules` in `backend/src/naruszenia/slices/incident_intake/application/use_cases/submit_incident.py` with the two new rule checks:
  - if `request.supervisory_authority_notified is True` and (`request.supervisory_notification_date is None` or `> today`) → raise.
  - if `request.org_has_dpo is True` and any of `dpo_name`, `dpo_email` is empty → raise `DpoContactRequired`; mirror for `False` and controller contact fields.
- [x] 4. Add unit tests under `backend/tests/unit/slices/incident_intake/test_business_rules.py` covering each new branch + the happy paths.

## P1.2 — Structural HTTP 422 envelope for business rules

- [x] 5. Refactor `backend/src/naruszenia/slices/incident_intake/adapters/driving/http.py` exception handler: replace `HTTPException(detail=str(exc))` with `HTTPException(status_code=422, detail=[{"loc": exc.loc, "msg": exc.message, "type": exc.code}])` for all `IncidentValidationError` subclasses.
- [x] 6. Extend the kernel's `loc`/`code` contract: every existing `IncidentValidationError` subclass (delay-reason missing, breach-cause-detail missing, etc.) MUST declare its `loc` and `code` attributes. No subclass may surface as a plain string anymore.
- [x] 7. Frontend: no code change — the existing `parseValidationError` is already this shape. Add one integration test under `frontend/src/features/incident-form/__tests__/` that submits a payload triggering a backend business-rule rejection and asserts the error routes to the correct field via RHF.
- [x] 8. Backend BDD: add 3 scenarios to `backend/tests/bdd/features/incident-intake.feature` matching the spec-delta's scenarios for P1.1 + P1.2 (supervisory date missing, supervisory date future, breach_cause OTHER without detail surfaces with loc).

## P1.3 — Login endpoint rate-limit (PRD-018)

- [x] 9. In `backend/src/naruszenia/app/composition.py`, register `app.state.limiter = Limiter(key_func=get_remote_address)` unconditionally (not gated on `NARUSZENIA_ENV=production`).
- [x] 10. Add `@limiter.limit("5/minute")` decorator on `login_endpoint` in `backend/src/naruszenia/slices/auth/adapters/driving/http.py`. Read the rate value from `Settings.login_rate_limit_per_minute`; default 5 in prod, 50 in dev.
- [x] 11. Configure the slowapi 429 handler to return `{"detail":"rate_limited"}` with a `Retry-After` header (slowapi default behaviour, just confirm it emits the header).
- [x] 12. BDD: add 3 scenarios to `backend/tests/bdd/features/auth.feature` matching the auth delta (sixth request throttled in prod, limiter registered in dev, different IPs don't share bucket).

## P1.4 — Optimistic concurrency on incident PATCH

- [x] 13. Alembic migration `add_incident_version`: `ALTER TABLE incident ADD COLUMN version INTEGER NOT NULL DEFAULT 1;` plus the `audit_event` enum check-constraint update (adding `ATTACHMENT_DOWNLOADED` and `ARCHIVAL_PERSONAL_DATA_ERASED` — these are needed for P1.5 + P1.6 too, so keep them in one migration).
- [x] 14. Update the `incident` SQLAlchemy model in the intake slice's `adapters/driven/models.py` to declare the new `version` column.
- [x] 15. Add `IncidentVersionConflict` exception in the admin-review slice's `domain/exceptions.py` carrying `current_version: int`, `current_state: dict`, `submitted_state: dict`.
- [x] 16. In `backend/src/naruszenia/slices/admin_review/application/use_cases/update_incident.py`:
  - Read the `If-Match` header value from the HTTP layer (use a new `Settings.enforce_if_match` flag default False during the deprecation window).
  - SELECT incident with version.
  - On mismatch raise `IncidentVersionConflict`.
  - UPDATE ... WHERE id=:id AND version=:expected; if 0 rows raise `IncidentVersionConflict`.
  - Increment version on successful update.
- [x] 17. In `backend/src/naruszenia/slices/admin_review/adapters/driving/http.py`:
  - GET /api/incidents/{public_id} returns `ETag: "<version>"` and includes `version` in the JSON body.
  - PATCH /api/incidents/{public_id} parses `If-Match`; on `IncidentVersionConflict` returns HTTP 409 with the diff envelope.
  - When `Settings.enforce_if_match` is True AND header is missing → HTTP 428.
  - When False AND header is missing → proceed but emit `Deprecation: true` response header.
- [x] 18. Frontend `frontend/src/features/admin-incident-detail/api/getIncident.ts` and `useIncident.ts`: extract ETag and expose as `version`.
- [x] 19. Frontend `frontend/src/features/admin-incident-detail/api/patchIncident.ts`: add `If-Match` header from current `version`.
- [x] 20. Frontend `frontend/src/features/admin-incident-detail/components/IncidentPatchForm.tsx`: handle 409 by rendering a `<ConflictResolver>` sub-component with the per-field picker described in the design.
- [x] 21. BDD: add scenarios to `backend/tests/bdd/features/admin-review.feature` (matching version increments, 409 envelope shape, missing If-Match in deprecation window, missing If-Match after window).
- [x] 22. BDD: add scenarios to `frontend/tests/bdd/features/admin_panel.feature` for the conflict UI and the "keep mine / use server" picker flow.

## P1.5 — Retention preserves audit trail

- [x] 23. Rewrite `backend/src/naruszenia/slices/audit_log/application/use_cases/enforce_retention.py` (or whichever module currently DELETEs from audit_event):
  - Stop deleting audit_event rows.
  - Null only the personal-data columns on `incident` (full list in design.md §D4).
  - Write one new `audit_event` of `event_type="ARCHIVAL_PERSONAL_DATA_ERASED"` per processed incident, payload includes the erased column list, `actor_id=None`, `actor_ip=None`.
  - Preserve the existing `archival_deletion_log` write for ops metadata about the run itself (not per-incident).
- [x] 24. Add the `ARCHIVAL_PERSONAL_DATA_ERASED` enum value to `backend/src/naruszenia/kernel/observability/audit_event.py`.
- [x] 25. Update the existing retention BDD scenarios in `backend/tests/bdd/features/audit-log.feature`: replace assertions that incidents are deleted with assertions that personal-data columns are NULL and audit rows are preserved.
- [x] 26. Add three new scenarios to the same file matching the audit-log delta (retention pass preserves audit trail; payload lists erased columns; dry-run reports diff without writing).

## P1.6 — `ATTACHMENT_DOWNLOADED` first-class event_type

- [x] 27. Add `ATTACHMENT_DOWNLOADED` enum value to `backend/src/naruszenia/kernel/observability/audit_event.py`.
- [x] 28. Update `backend/src/naruszenia/slices/attachments/application/use_cases/download_attachment.py` (the file the compliance agent flagged at lines 83-95): write `event_type=AuditEventType.ATTACHMENT_DOWNLOADED` directly; keep `payload.attachment_id` + `payload.original_filename` but remove the `payload.kind` indirection.
- [x] 29. Frontend `AuditTimeline` component (in `frontend/src/features/admin-incident-detail/components/AuditTimeline.tsx`): add the new `ATTACHMENT_DOWNLOADED` row renderer; KEEP the legacy `INCIDENT_UPDATED + payload.kind` fallback so historical rows still render.
- [x] 30. BDD: 2 scenarios (one backend in `attachments.feature` for the audit fan-out; one frontend in `admin_panel.feature` for the timeline row).

## P1.7 — CSV-injection escape on register export

- [x] 31. Create `backend/src/naruszenia/slices/export/domain/csv_safety.py` exporting `escape_csv_cell(value: str) -> str`. Prefix any string starting with `=`, `+`, `-`, `@`, `\t`, or `\r` with a single `'`. Pure function.
- [x] 32. Apply `escape_csv_cell` in `backend/src/naruszenia/slices/export/domain/csv_projection.py` before every cell handed to `csv.writer`.
- [x] 33. Unit tests under `backend/tests/unit/slices/export/test_csv_safety.py` covering each formula-prefix character + the OWASP example payloads + the safe-cell pass-through.
- [x] 34. BDD: 3 scenarios in `backend/tests/bdd/features/export.feature` matching the export delta (note starting with `=` escaped; safe text unchanged; ISO date unchanged).

## P1.8 — `attachments.feature` BDD coverage

- [x] 35. Create `backend/tests/bdd/features/attachments.feature` with scenarios for: happy upload @PRD-013, MIME spoof rejection @PRD-013, size cap @PRD-013, filename traversal @PRD-013, total-size cap @PRD-013, soft-hide audit @PRD-036, un-hide audit @PRD-036. Each scenario carries its `@PRD-###` tag.
- [x] 36. Implement matching pytest-bdd step definitions under `backend/tests/bdd/steps/attachments_steps.py`. Reuse existing fixtures (auth headers, incident factory) where possible — no new fixture frameworks. (Steps live in `backend/tests/bdd/test_attachments_bdd.py` per the repo's pytest-bdd 8 convention — every other slice follows the same pattern.)
- [x] 37. Verify `pytest -m bdd -k "@PRD-013"` collects at least 5 scenarios and `pytest -m bdd -k "@PRD-036"` collects at least 2.

## P1.9 — Rate-limit on export endpoints

- [x] 38. Add `@limiter.limit("30/minute")` decorators on the CSV and PDF export routes in `backend/src/naruszenia/slices/export/adapters/driving/http.py`. Dev value 300/minute via Settings.
- [x] 39. Make sure the 429 handler returns the same `{"detail":"rate_limited"}` envelope used by intake + auth.
- [x] 40. BDD: 2 scenarios in `export.feature` matching the export-rate-limit delta (31st CSV throttled; PDF shares the same bucket).

## P1.10 — Frontend logout latch

- [x] 41. Add `setLoggingOut(value: boolean) -> void` to `frontend/src/shared/api/apiFetch.ts` as a module-level setter. Gate the refresh-once path on the latch: while true, 401 does NOT trigger refresh and any pending refresh's `setAccessToken` callback is no-op.
- [x] 42. Update `frontend/src/features/admin-auth/hooks/useAuth.ts` `logout()`: `setLoggingOut(true)` → `await logoutRequest()` → `setAccessToken(null)` + `setRefreshFailed(false)` + `queryClient.clear()` → `setLoggingOut(false)`.
- [x] 43. Add a unit test under `frontend/src/shared/api/__tests__/httpClient.test.ts` (or a sibling) that simulates a 401 arriving during the latch window and asserts no refresh is issued, the request resolves to `{ok:false, error:{kind:"unauthorized"}}`, and the redirect-to-login event fires.
- [x] 44. BDD: 2 scenarios in `frontend/tests/bdd/features/admin_panel.feature` matching the logout-latch delta (request in flight at logout cannot resurrect session; latch releases after logout completes).

## Cross-cutting verification

- [x] 45. Run `make precommit` from repo root: backend ruff + format + mypy + arch + import-linter + fast pytest, PRD traceability, frontend typecheck + lint + vitest. All green before merge.
- [x] 46. Rebuild the backend Docker image: `docker compose build backend && docker compose up -d backend` and verify the migration runs cleanly against a populated dev DB (use `docker compose exec postgres pg_dump` to snapshot first).
- [x] 47. Smoke test the full flow end-to-end from the running frontend at http://localhost:5173: log in → list incidents → edit two from two browser windows simultaneously to confirm 409 surfaces → upload an attachment → download it → check audit timeline shows `ATTACHMENT_DOWNLOADED` row → CSV export → verify formula-prefixed note is escaped in the downloaded file (open in any spreadsheet app).
