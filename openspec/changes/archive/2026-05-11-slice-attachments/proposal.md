---
change: slice-attachments
status: proposed
covers: [PRD-013]
author: backend-developer
date: 2026-05-10
research:
  - docs/research/schema-formularza.md §I
  - docs/research/architektura-szkic.md §4 (File Upload Abuse)
---

# Proposal: slice-attachments

## Why (rationale)

`docs/research/schema-formularza.md §I` defines the attachment field block: up to 5 files,
maximum 10 MB combined, with an explicit allowed-type list (PDF, PNG, JPG, JPEG, TXT, LOG,
CSV, DOCX, XLSX). These files document forensic logs, screenshots, correspondence, and
third-party audit reports that a DPO or incident responder needs to attach to a breach record
during triage — not at submission time.

`docs/research/architektura-szkic.md §4` classifies file upload as a top-priority OWASP
surface. The prescribed mitigations are: MIME validation via python-magic (not relying on
Content-Type header), UUID filename on disk (no original name in path, defeating path
traversal), and storage outside the web root. The sketch explicitly names `StoragePort` as
the abstraction layer so a future S3 migration requires only an adapter swap — not a domain
change.

The system cannot consider a breach record complete without supporting documentary evidence.
Admin users upload this evidence post-intake, during the review and triage workflow that
follows initial reporter submission. The slice provides: (1) admin upload with MIME
validation and size enforcement, (2) admin list of attachment metadata per incident, and
(3) admin download with MIME-correct streaming response.

## Scope — v1 ships admin-side upload only

Reporter-side attachments (the inline file field in schema-formularza.md §I as part of the
public form) are intentionally excluded from v1. In the public form workflow, reporters
submit the form body and file attachments together via multipart in a single request — this
is handled inside the `incident-intake` slice's own POST endpoint. The `attachments` slice
covers the separate post-triage upload path used by the DPO/admin: attaching additional
evidence documents discovered during investigation after the incident has been recorded.

## What

### HTTP endpoints

| Method | Path | Auth | Rate-limited |
|---|---|---|---|
| `POST` | `/api/incidents/{public_id}/attachments` | Admin JWT required | Yes (upload) |
| `GET` | `/api/incidents/{public_id}/attachments` | Admin JWT required | No |
| `GET` | `/api/incidents/{public_id}/attachments/{attachment_id}/download` | Admin JWT required | No |
| `PATCH` | `/api/incidents/{public_id}/attachments/{attachment_id}` | Admin JWT required | No |

### Domain objects (new)

- `Attachment` entity (id, incident_id, filename_original, filename_stored, mime_type, size_bytes, uploaded_by, uploaded_at, is_hidden)
- `AttachmentMetadata` value object (for list response — no file bytes)
- `UploadRequest` value object (incident_public_id, file_bytes, filename_original, mime_hint)
- `UploadConstraints` frozen dataclass (max_size_bytes, allowed_mimes: frozenset, max_files_per_incident)

### Storage

- New `attachment` table in PostgreSQL (FK → `incident` ON DELETE CASCADE, FK → `user` ON DELETE SET NULL, `is_hidden BOOLEAN DEFAULT FALSE`)
- `LocalFileStorage` adapter implementing `FileStorage` Protocol
- Files written to `<attachments_dir>/<incident_uuid>/<uuid4>.<safe_ext>`
- `attachments_dir` and `max_attachment_size_mb` sourced from `kernel.identity.config.Settings`
  and injected via composition root — the slice never reads `os.environ` directly

## In scope

- Admin upload: multipart/form-data; MIME validation via python-magic; size enforcement
  (per-file and per-incident total); UUID-renamed storage; audit log on upload
- Admin list: metadata array (no bytes); scoped strictly to the requested incident; hidden
  attachments excluded by default (PRD-036)
- Admin download: streamed bytes with correct `Content-Type` and `Content-Disposition`
  headers; audit log on download
- Admin soft-hide: `PATCH` endpoint to set `is_hidden=true/false` (PRD-036); no data deletion;
  audit events `ATTACHMENT_HIDDEN` and `ATTACHMENT_UNHIDDEN` logged
- IDOR protection: attachment_id looked up within the incident's scope — wrong incident
  returns 404, not 403
- Rate limiting on upload endpoint via kernel `RateLimiter`
- Audit event `ATTACHMENT_UPLOADED`, `ATTACHMENT_DOWNLOADED`, `ATTACHMENT_HIDDEN`, and
  `ATTACHMENT_UNHIDDEN` written in same transaction

## Out of scope

- **Reporter-side attachments**: inline upload in the public form goes through `slice-incident-intake`
  directly. A separate PRD would be required to split this into its own flow.
- **Antivirus / malware scanning**: ClamAV or equivalent is not in the diploma project stack.
  Flagged as a future enhancement.
- **Presigned URLs**: requires object-storage backend (S3/MinIO). Not applicable to v1 local FS.
- **S3 / object storage backend**: `StoragePort` Protocol makes this a single adapter change in
  the future, but v1 ships `LocalFileStorage` only.
- **Hard delete**: v1 implements soft-hide only (PRD-036). Hard deletion is deferred pending
  regulatory requirements around document destruction certification.

## PRDs covered

- **PRD-013** — Admin uploads supporting documents; validated and stored securely.
  This slice is the primary and sole implementation target.

## PRD gaps flagged for prd-keeper

1. **Reporter-side attachment path unowned** — The public form defines up to 5 files in
   schema-formularza §I, but no PRD explicitly governs the reporter-side multipart handling
   in `incident-intake`. PRD-004 (staged submission) is the closest parent; a sub-requirement
   for inline attachment handling should be added there or as a new PRD.

## PRD drift to fix (for prd-keeper)

`backend/tests/acceptance/test_incident_intake_acceptance.py` line 4 lists `PRD-013` in the
module-level `Covers:` docstring, but the intake acceptance test does not exercise attachments.
It exercises risk-score computation which is **PRD-012**. The `prd-keeper` agent must:

1. Remove `PRD-013` from the `Covers:` docstring of `test_incident_intake_acceptance.py`.
2. Add `PRD-012` to the same `Covers:` docstring (already done in prd-keeper session).
3. Verify the traceability script no longer flags PRD-013 as covered-by-intake.
4. Verify PRD-013 remains an orphan until this `slice-attachments` change lands and its
   acceptance test is added.
