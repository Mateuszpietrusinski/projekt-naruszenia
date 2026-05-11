# Design: chore-quality-pass

## Context

The MVP is feature-complete and runs in Docker Compose (postgres + backend) plus a native Vite frontend. Ten P1 quality gaps were identified by a four-agent parallel investigation; this design captures the architectural decisions for each, grouped by theme so the implementation order minimises rework. The change is bundled deliberately — every gap is small individually but several share infrastructure (the audit-event-type registry, the rate-limiter, the validation-error mapper). Splitting would force two of those shared edits across changes.

Stakeholders: the diploma graders (final demo 2026-06-24), the DPO persona who will use the panel, and the implicit UODO inspector persona that the PRD targets.

## Goals / Non-Goals

**Goals**
- Close all ten P1 gaps with the minimum viable change per gap.
- Preserve the existing slice boundaries — no cross-slice imports added, no shared base classes invented.
- Keep the changeset reviewable: each gap has its own subsection in `tasks.md` and its own dedicated BDD scenario(s).
- Migration must be zero-downtime on a populated database (existing incidents get `version=1`, audit_event rows are not rewritten).

**Non-Goals**
- No new product features. Every change is either a tightening of an existing PRD or a fix for a divergence between code and the published spec.
- No upgrade to vitest 3 / pre-commit / openspec tooling — those are separate chores already on the backlog.
- No retroactive WCAG audit of the admin panel — frontend-public-form has PRD-024 coverage; admin panel doesn't claim AA conformance.
- No re-grammar of the eight legacy main specs in `openspec/specs/` (`## Purpose` + `## Requirements`) — that is a separate `chore-spec-grammar-retrofit`.

## Decisions

### D1 — 422 envelope shape is FastAPI's native shape

Backend domain `IncidentValidationError` subclasses currently surface as `HTTPException(detail=str(exc))`. The fix: each exception carries a `loc: tuple[str, ...]` and `code: str`; the HTTP layer maps them to FastAPI's standard `{"detail":[{"loc":[...], "msg":"...", "type":"..."}]}`. We do NOT invent a third shape. The frontend's `parseValidationError.ts` already expects this shape — only the backend is catching up.

**Alternatives considered**
- Custom envelope `{"errors":[{"field":..., "message":...}]}` — rejected: forces the frontend mapper to support two shapes during the transition.
- Per-error HTTP status code (each rule → 4xx variant) — rejected: HTTP doesn't have enough 4xx slots and the frontend has a clean field-routing path already.

### D2 — Conditional validators move from "frontend Zod only" to "backend Pydantic + domain rule"

PRD-033 (supervisory date when notified) and PRD-034 (DPO vs controller contact mutual exclusion) are validated only in the frontend Zod schema today. They become **domain-layer** rules in the intake slice: new `IncidentValidationError` subclasses raised from `_validate_business_rules`. Pydantic-level `model_validator` is NOT used because it lives in the adapter layer and would prevent the slice from raising semantic errors from the domain. The domain stays the single source of truth; the HTTP layer translates exceptions to envelopes.

### D3 — Optimistic concurrency via `incident.version` column

`PATCH /api/incidents/{public_id}` accepts `If-Match: <integer-version>`. Use case:
1. SELECT `version` along with the row.
2. If `If-Match` header is present and doesn't match → raise `IncidentVersionConflict` → HTTP 409 with the current version + a diff of the user's submitted fields vs. server's current state.
3. UPDATE WHERE `id=:id AND version=:expected` and increment `version`.
4. If 0 rows updated (lost the race after the SELECT) → 409 same as #2.

The frontend reads `ETag: "<version>"` from the GET response, sends it back as `If-Match` on PATCH. React Query's `mutation.onError` opens a "your edit · server's edit · which to keep" picker.

**Alternatives considered**
- Pessimistic row-lock with `SELECT ... FOR UPDATE` — rejected: kills concurrent reads, doesn't scale beyond demo size, doesn't compose with the existing read-then-mutate sequence.
- Last-write-wins with a banner "another admin recently edited" — rejected: still loses data, just hides it behind a smaller font.
- Per-field merge — rejected: too clever; the audit log doesn't capture mid-merge state.

**Deprecation path**: requests without `If-Match` are allowed for one release with a `Deprecation` response header, then required.

### D4 — Retention preserves the breach register

Current `enforce_retention.py` DELETEs from `audit_event` where `incident_id` is being purged AND from `incident`. Both lose Art. 33 ust. 5 evidence. New rule: retention NULLs personal-data columns on `incident` (`reporter_first_name`, `reporter_last_name`, `reporter_email`, `reporter_phone`, `incident_summary`, `incident_description`, `notification_delay_reason`, `breach_cause_detail`, `risk_justification`, `consequences_description`, `containment_measures`, `remediation_measures`, `communication_with_subjects`, `subjects_notification_reason`, `dpo_name`, `dpo_email`, `dpo_phone`, `controller_contact_name`, `controller_contact_email`, `reporter_ip`) and writes one new audit event of type `ARCHIVAL_PERSONAL_DATA_ERASED` with payload `{"erased_columns":[...]}`. The audit timeline survives, the personal data does not.

The existing `archival_deletion_log` table stays for compliance metadata about WHEN the retention job ran.

**Alternatives considered**
- Move retained `incident` rows to a separate `incident_archive` table — rejected: doubles the storage path, breaks the FK from `audit_event.incident_id`, complicates the SQL the admin panel uses.
- Cryptographic erasure (encrypt PII at rest with a per-incident key, throw the key away on retention) — rejected: more cryptographic surface than this MVP justifies; revisit in a future hardening change.

### D5 — Audit event type is a first-class column, not buried in payload

Current state has `event_type='INCIDENT_UPDATED'` with `payload.kind` carrying the real type for some events (most notably `ATTACHMENT_DOWNLOADED`). Decision: promote every `payload.kind` value that auditors would query into a first-class `AuditEventType` enum entry. New enum entries this change adds: `ATTACHMENT_DOWNLOADED`, `ARCHIVAL_PERSONAL_DATA_ERASED`. The enum lives in the kernel (`kernel/observability/audit_event.py`) so every slice that writes audit events uses the same canonical names.

### D6 — Rate-limit decorator wired in all environments

Today the limiter is wired only when `NARUSZENIA_ENV=production`. The auth login endpoint additionally lacks the decorator entirely. Decision: register the limiter unconditionally on `app.state.limiter`; wire decorators on every PRD-mandated endpoint (`POST /api/auth/login`, `POST /api/incidents`, `GET /api/incidents/export.csv`, `GET /api/incidents/{public_id}/export-uodo-draft.pdf`). Dev convenience: development limits are 10× the production values so manual testing isn't impeded.

### D7 — Frontend logout latch in the API layer, not the React tree

The race we observed: a 401 in flight when the user clicks Logout → `apiFetch`'s refresh-once path swaps in a new token → `queryClient.clear()` runs → but the next render reads a stale-cached query that was repopulated post-clear. Fix: `apiFetch` exposes a module-level `setLoggingOut(true)` setter; `useAuth.logout()` sets it BEFORE awaiting `logoutRequest()`, then clears the cache, then releases it. While the latch is set, `apiFetch` never replays a refreshed request — it returns a synthetic `{ok:false, error:{kind:"unauthorized"}}` and emits `redirect-to-login`. Keeps the React tree out of the race entirely.

### D8 — CSV injection escape is a single helper in the export slice's domain layer

`escape_csv_cell(value: str) -> str` lives in `slices/export/domain/csv_safety.py`. Any cell that starts with `=`, `+`, `-`, `@`, `\t`, or `\r` is prefixed with a single quote. Applied uniformly in `csv_projection.py` before handing rows to `csv.writer`. Unit-tested with the OWASP example payloads.

### D9 — `attachments.feature` is authored fresh, not auto-translated

`openspec/specs/attachments/spec.md` is in the legacy `## Scenario NN —` format (the spec-grammar retrofit is out of scope). The new BDD feature file is hand-authored to match the existing slice behaviour, with one scenario per code path (happy upload, MIME spoof rejection, size cap, filename traversal, total-size cap, soft-hide, un-hide). Each scenario tags `@PRD-013` or `@PRD-036`.

## Risks / Trade-offs

- **[D3 — `If-Match` migration]** Existing frontend builds during deploy may not send `If-Match` yet. → Mitigation: one-release deprecation window where the header is optional. After the deprecation window, missing `If-Match` is a 428 Precondition Required.
- **[D4 — Retention preserves audit]** The audit_event table will grow monotonically. → Mitigation: PRD-025 retention pass already runs monthly; the byte cost of an audit row is ~200B; at 1000 incidents × 20 events × 200B = 4 MB/yr, well within demo budget.
- **[D5 — New enum values]** Existing JSON payloads in `audit_event.payload.kind` for already-downloaded attachments will not be auto-rewritten. → Mitigation: the admin timeline component reads BOTH `event_type` and `payload.kind` and shows the union, so historical rows still render correctly. New rows use only `event_type`.
- **[D7 — Latch]** A subtle ordering bug in the latch could brick logout (e.g., latch set but never cleared). → Mitigation: dedicated unit test that simulates a stuck logout request and asserts the latch is cleared after a 5-second timeout.
- **[D8 — CSV escape]** Aggressive escaping can corrupt fields that legitimately start with `-` (e.g. negative numbers, ISO-8601 dates after sort columns). → Mitigation: the breach register has no numeric columns that start with `-`; date columns are formatted `YYYY-MM-DD` which the escape ignores (only escapes when the leading `-` is followed by non-digit characters? — actually OWASP says escape unconditionally; we accept the cosmetic single quote on dates as a known trade-off and document it).
- **[Bundling]** Ten P1s in one change is harder to revert than ten singletons. → Mitigation: tasks.md is grouped so individual P1s can be reverted by a `git revert` of their task-block commit, and the BDD scenarios are independent.

## Migration Plan

1. **Backend migration** — single Alembic revision `add_incident_version_and_audit_event_types`:
   - `ALTER TABLE incident ADD COLUMN version INTEGER NOT NULL DEFAULT 1;`
   - Update the `audit_event.event_type` CHECK constraint (or drop / recreate if it's an enum type) to include `ATTACHMENT_DOWNLOADED` and `ARCHIVAL_PERSONAL_DATA_ERASED`.
2. **Code rollout** — backend container is rebuilt from `docker compose build backend`. Entrypoint runs the new migration on start. Frontend Vite build picks up the `ETag` / `If-Match` round-trip and the logout latch on `npm run build`.
3. **Compatibility window** — for one release cycle, the PATCH endpoint accepts missing `If-Match` and logs a `Deprecation` header. Frontend always sends it from this release on. After one release, the missing-header path becomes 428.
4. **Retention semantics rollout** — the new `enforce_retention.py` runs in `--dry-run` mode for the first scheduled execution after deploy; ops checks the planned diff in logs; then the next scheduled run executes for real.
5. **Rollback** — `alembic downgrade -1` drops the `version` column and reverts the audit_event check constraint. The frontend is forward-compatible (it tolerates `version` being absent from the response).

## Open Questions

- **OQ1** — should the 409 Conflict diff payload include ALL fields, or only the ones that actually differ between the user's submission and the server's current state? Smaller payload, but the picker UI is more complex. **Default decision**: only-differs.
- **OQ2** — `If-Match` value: integer version or opaque ETag string? **Default decision**: integer (`"3"`), simpler debugging, matches our 1-N row counter.
- **OQ3** — when the retention job nulls personal-data columns, does it write ONE audit event per incident, or ONE batch event per scheduled run? **Default decision**: one per incident, so the timeline of any single incident shows the erasure inline. Acceptable cost given the small expected volume.
- **OQ4** — `ARCHIVAL_PERSONAL_DATA_ERASED` payload: do we record which exact columns were nulled, or just a count? **Default decision**: record the column name list, so a future auditor can verify the scope of erasure without consulting the code. Bounded list (~20 columns), cheap.
