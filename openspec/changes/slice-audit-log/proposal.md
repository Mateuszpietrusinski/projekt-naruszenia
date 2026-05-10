# Proposal: slice-audit-log

## Research citations

This change implements requirements drawn from:

- `docs/research/regulacje.md §4` — Art. 33 ust. 5 RODO requires that the administrator documents **all** breaches in an internal register that must remain **available to the supervisory authority** (UODO). The register must include circumstances, consequences, categories and counts of affected persons, remedial actions, and the rationale for (not) notifying UODO. The audit log slice delivers the read surface and lifecycle enforcement for this register.
- `docs/research/architektura-szkic.md §4` — A09 Security Logging maps to: "każda operacja w `audit_event`; tabela read-only przez API". This slice exposes the read-only API surface and enforces read-only by providing **no** write, update, or delete endpoints. A09 also maps to A08 (Data/Software Integrity): the `archival_deletion_log` table ensures every deletion event is itself recorded, making the deletion lifecycle auditable.
- `docs/prd.md PRD-016` — Reporter IP must be anonymised after 72 hours via a scheduled job running daily. The `anonymise_old_ips` job in this slice handles that obligation for both `audit_event.actor_ip` and `incident.reporter_ip`.
- `docs/prd.md PRD-019` — All admin actions must be written to an immutable audit log. This slice enforces immutability on the **read path** — no mutation endpoint is exposed. The kernel `AuditLog` port (writing path) is not touched here.
- `docs/prd.md PRD-020` — The audit log must be exposed only through read-only endpoints. This slice owns both admin-scoped read endpoints (`GET /api/audit-events`, `GET /api/audit-events.csv`) and guarantees no UPDATE/DELETE/INSERT path exists via the API.
- `docs/prd.md PRD-025` — Incidents and audit events must be purged after 12 months via a daily job. Deletion must be logged to an immutable archival table for compliance audits. The `enforce_retention` job and the `archival_deletion_log` table implement that requirement.

## Why

GDPR Art. 33 (5) mandates a register that supervisory authorities can inspect at any time. An audit log that can be deleted or edited by the same user who controls incidents would fail that requirement. This slice provides two things:

1. **Read access** — a paginated, filterable, exportable admin-only view of all `audit_event` rows, satisfying Art. 33 (5)'s "available to supervisory authority" obligation (PRD-019, PRD-020).

2. **Lifecycle enforcement** — two scheduled jobs that enforce the data-minimisation (Art. 5 RODO) and retention-limitation (Art. 5 ust. 1 lit. e) obligations. Both obligations operate on the same tables (`audit_event`, `incident`) and are best co-located: they share a test harness, a `Clock` port for deterministic testing, and a common concern (time-gated mutation of audit-adjacent data).

Keeping anonymisation and retention in a single slice avoids splitting a cohesive lifecycle concern across multiple slices while preserving the "no writes via API" contract — the only mutations this slice performs are background jobs invoked by the composition root's scheduler, never by HTTP callers.

## What

### HTTP surface

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `GET` | `/api/audit-events` | JWT admin | Paginated, filtered list of audit events |
| `GET` | `/api/audit-events.csv` | JWT admin | CSV export of the same query |

Filtering parameters for both endpoints: `event_type`, `incident_id`, `actor_id`, `date_from`, `date_to`, `limit`, `offset`.

### Scheduled job callables

Both job callables have the signature `(now: datetime, dry_run: bool = False) -> JobResult` — pure functions, no scheduler coupling, directly testable. The composition root passes them to APScheduler at startup.

| Callable | Trigger | PRD |
|---|---|---|
| `anonymise_old_ips(now, dry_run)` | Daily 01:00 UTC | PRD-016 |
| `enforce_retention(now, dry_run)` | Daily 02:00 UTC | PRD-025 |

### New DDL

`archival_deletion_log` table — one row per `enforce_retention` execution, recording how many rows were deleted and from which table, when, under which retention period, and by whom (`"system"` for scheduled runs, admin UUID for any future manual trigger).

### Driven adapters (new Protocols, owned by this slice)

- `AuditEventReader` — query `audit_event` rows with filters and pagination; no write methods.
- `IpAnonymiser` — UPDATE `audit_event.actor_ip = NULL` and `incident.reporter_ip = NULL` for rows older than the grace period.
- `RetentionEnforcer` — DELETE `audit_event` rows older than the retention window; cascade or explicitly delete associated `incident` rows; return deleted counts.
- `DeletionLogWriter` — INSERT one `archival_deletion_log` row per `enforce_retention` run.
- `Clock` — returns `datetime.now(UTC)`; replaceable with a fixed-time fake in tests.

## In scope

- `GET /api/audit-events` (paginated, filtered, JWT-protected).
- `GET /api/audit-events.csv` (same query, CSV content-type, JWT-protected).
- `anonymise_old_ips` job callable (anonymises `audit_event.actor_ip` and `incident.reporter_ip` for rows older than 72 hours).
- `enforce_retention` job callable (deletes rows older than 12 months, writes `archival_deletion_log`).
- `archival_deletion_log` Alembic migration.
- Slice-local `AuditLogAuditEventType` StrEnum supplement (for `IP_ANONYMISED` and `ARCHIVAL_DELETION` event types emitted by the jobs themselves).

## Out of scope

- **Writing fresh audit events** — the kernel `AuditLog` port is the write path; owned by producing slices (intake, auth, admin-review). This slice never calls `AuditLog.append` for business operations. The two jobs do emit one audit event each upon completion (to record the job ran), which they write via the same kernel `AuditLog` port.
- **Incident-scoped audit timeline** — `GET /api/incidents/{public_id}/audit` lives in `slice-admin-review`. This slice covers the cross-incident admin-level log view only.
- **Scheduler wiring** — the composition root (`app/composition.py`) registers the job callables with APScheduler. This slice only exposes the callables.
- **Manual HTTP triggers for jobs** — admin-triggered manual anonymisation or retention run is flagged as a PRD gap below.

## PRD requirements covered

| PRD ID | How this slice covers it |
|---|---|
| PRD-016 | `anonymise_old_ips` job sets `audit_event.actor_ip = NULL` and `incident.reporter_ip = NULL` for rows older than 72 h. Writes one `IP_ANONYMISED` audit event per anonymised row. |
| PRD-019 | No UPDATE/DELETE/INSERT endpoint is exposed. Immutability is enforced by the absence of mutation routes. |
| PRD-020 | `GET /api/audit-events` and `GET /api/audit-events.csv` are the only endpoints; both are read-only. No PATCH, PUT, or DELETE endpoint exists for audit events. |
| PRD-025 | `enforce_retention` job deletes `audit_event` and `incident` rows older than 12 months; writes a `archival_deletion_log` entry per run. |

## PRD gaps flagged

The following requirements surface during design but have no existing PRD entry:

| Gap ID | Description | Suggested action |
|---|---|---|
| `PRD-GAP-AL-01` | Admin may want to manually trigger `anonymise_old_ips` without waiting for the next scheduled run (e.g. to respond to a data subject request). No HTTP trigger endpoint currently exists; the job is only scheduler-driven. Consider `POST /api/admin/jobs/anonymise-ips` (admin-only, idempotent, with `dry_run=true` support). | File as new PRD before archiving this change if the DPO use-case is confirmed. |
| `PRD-GAP-AL-02` | Admin may want to manually trigger `enforce_retention` for audit/compliance demonstration purposes. Consider `POST /api/admin/jobs/enforce-retention` (admin-only, dry_run support). | Same as above. |
| `PRD-GAP-AL-03` | The `archival_deletion_log` table records system-initiated deletions, but no read endpoint for it exists. A supervisory authority might ask to see the archival log directly. Consider `GET /api/audit-events/archival-log` (admin-only). | File if regulatory requirement is confirmed. |
| `PRD-GAP-AL-04` | PRD-016 specifies IP anonymisation as "truncated to subnet" (e.g. `192.168.1.0/24`), but the `audit_event` table stores `actor_ip` as `String(45)` (not `INET`). The job must handle both IPv4 and IPv6 subnet truncation consistently. The truncation algorithm should be specified (IPv4: zero last octet; IPv6: zero last 80 bits / keep first 48 bits). | Confirm truncation algorithm with DPO before implementation. |
