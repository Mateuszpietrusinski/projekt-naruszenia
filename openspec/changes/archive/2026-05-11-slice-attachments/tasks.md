---
change: slice-attachments
covers: [PRD-013]
---

# Tasks: slice-attachments

Checkboxes below are consumed by `slice-builder`. Complete them in order within each group;
groups marked "(parallel-safe)" may run concurrently with other groups at the same level.

---

## Group 1 — Domain layer (no I/O; pure Python)

- [x] Create `backend/src/naruszenia/slices/attachments/` directory tree:
      `domain/`, `application/ports/`, `application/use_cases/`, `adapters/driving/`,
      `adapters/driven/`, and `__init__.py` files at every level.
- [x] Implement `domain/value_objects.py`:
      `AttachmentId` (UUID alias), `IncidentId` (UUID alias), `AdminId` (UUID alias),
      `AttachmentMetadata` (frozen dataclass), `UploadRequest` (frozen dataclass),
      `UploadConstraints` (frozen dataclass with `max_size_bytes`, `allowed_mimes: frozenset[str]`,
      `max_files_per_incident: int = 5`). Full type annotations. Docstrings on every class.
- [x] Implement `domain/entities.py`:
      `Attachment` (frozen dataclass) with fields: `id`, `incident_id`, `filename_original`,
      `filename_stored`, `mime_type`, `size_bytes`, `uploaded_by: AdminId | None`,
      `uploaded_at`. Full type annotations + docstring.
- [x] Implement `domain/events.py`:
      `AttachmentUploaded` and `AttachmentDownloaded` (frozen dataclasses, inheriting from
      `DomainEvent` from `kernel.shared_kernel.events`). Include `attachment_id`,
      `incident_id`, `actor_id`, `filename_original` fields.
- [x] Implement `domain/exceptions.py`:
      `IncidentNotFound`, `AttachmentNotFound`, `FileTooLarge`, `MimeNotAllowed`,
      `TooManyAttachments` — all subclass `Exception`. One-line docstring each.
- [x] Write domain unit tests in `backend/tests/slices/attachments/domain/`:
      test `UploadConstraints` with boundary sizes; test that all exception types are
      catchable independently; test `Attachment` equality (frozen dataclass).

---

## Group 2 — Application ports (no I/O; Protocol definitions)

- [x] Implement `application/ports/driving.py`:
      `UploadAttachment`, `ListAttachments`, `DownloadAttachment` as `typing.Protocol`.
      Each Protocol has a single `__call__` method. Docstrings describe pre- and
      post-conditions, not implementation.
- [x] Implement `application/ports/driven.py`:
      `AttachmentRepository`, `FileStorage`, `MimeValidator`, `AuditLog`, `Clock`,
      `IncidentLookup` as `typing.Protocol`. Each method fully type-annotated.
      `AuditLog.append` accepts `AuditEntry` from `kernel.shared_kernel`. `Clock.now()`
      returns `Timestamp` from `kernel.shared_kernel.types`.
- [x] Write Protocol-shape tests in `backend/tests/slices/attachments/application/`:
      Verify that fake implementations satisfy `isinstance(fake, Protocol)` using
      `typing.runtime_checkable` (add `@runtime_checkable` in Protocol definitions for
      test purposes only; remove before final commit if it adds runtime overhead).

---

## Group 3 — Use cases (parallel-safe with Group 4)

- [x] Implement `application/use_cases/upload_attachment.py`:
      Factory function `make_upload_attachment(repo, file_storage, mime_validator, audit_log, clock, incident_lookup, constraints) -> UploadAttachment`.
      Logic: (1) resolve `incident_id` via `IncidentLookup` → 404 if not found;
      (2) check `repo.count_by_incident` <= `constraints.max_files_per_incident - 1` → `TooManyAttachments`;
      (3) check `len(request.file_bytes) <= constraints.max_size_bytes` → `FileTooLarge`;
      (4) call `mime_validator.detect(request.file_bytes)` → `MimeNotAllowed` if not in `constraints.allowed_mimes`;
      (5) secondary blocklist check for executable MIME types → `MimeNotAllowed`;
      (6) generate `uuid4` stored filename; derive safe extension from detected MIME;
      (7) call `file_storage.write(path, bytes)`; (8) call `repo.save(attachment)`;
      (9) call `audit_log.append(ATTACHMENT_UPLOADED entry)`;
      (10) return `AttachmentMetadata`.
      All steps are sequential; failure at any step aborts without partial side effects.
      Full docstring. `mypy --strict` compliant.
- [x] Implement `application/use_cases/list_attachments.py`:
      Factory `make_list_attachments(repo, incident_lookup) -> ListAttachments`.
      Logic: resolve `incident_id` → 404; call `repo.list_by_incident`; map to
      `AttachmentMetadata` list. No audit event (read-only list; not a sensitive
      individual access).
- [x] Implement `application/use_cases/download_attachment.py`:
      Factory `make_download_attachment(repo, file_storage, audit_log, incident_lookup) -> DownloadAttachment`.
      Logic: resolve `incident_id` → 404; call `repo.get(attachment_id, incident_id)` →
      `AttachmentNotFound` if None (IDOR protection: wrong incident_id returns 404);
      call `file_storage.read(path)`; call `audit_log.append(ATTACHMENT_DOWNLOADED entry)`;
      return `(bytes, mime_type)`.
- [x] Write application unit tests with fake adapters in
      `backend/tests/slices/attachments/application/`:
      - `test_upload_attachment.py`: happy path; file-too-large; MIME not allowed; too many attachments;
        incident not found; executable MIME rejection.
      - `test_list_attachments.py`: empty list; non-empty list; incident not found.
      - `test_download_attachment.py`: happy path with correct bytes; attachment not found;
        IDOR (attachment exists but wrong incident_id → 404).

---

## Group 4 — Driven adapters (parallel-safe with Group 3)

- [x] Implement `adapters/driven/sqlalchemy_attachment_repository.py`:
      SQLAlchemy 2.x async mapped class `AttachmentRow` (Table name: `attachment`).
      Implement `AttachmentRepository` methods: `save`, `list_by_incident`, `get` (scoped
      to `incident_id`), `count_by_incident`. Use parametrised queries only — no raw SQL.
      Docstring on class and each method.
- [x] Implement `adapters/driven/local_file_storage.py`:
      `LocalFileStorage` (frozen dataclass) holds `base_dir: Path`.
      `write(path, data)`: resolves full path as `base_dir / path`, creates parent dirs,
      writes bytes atomically (write to temp file, then `rename`). Raises `IOError` on failure.
      `read(path)`: reads and returns bytes. Raises `FileNotFoundError` if missing.
      Docstring explaining the atomic write strategy.
- [x] Implement `adapters/driven/magic_mime_validator.py`:
      `MagicMimeValidator` (frozen dataclass, no state). `detect(data)` calls
      `magic.from_buffer(data, mime=True)` and returns the MIME string.
      Document the python-magic version pinned (check via Context7 before adding to
      `pyproject.toml`). Confirm `python-magic` is already in kernel deps; if not, add
      via `/add-dep python-magic`.
- [x] Write adapter integration tests in `backend/tests/slices/attachments/adapters/`:
      - `test_sqlalchemy_attachment_repository.py` (`@pytest.mark.integration`):
        write a row and read it back; verify IDOR: `get(att_id, wrong_incident_id)` returns None;
        verify count increments; verify CASCADE delete when incident is removed.
      - `test_local_file_storage.py` (`@pytest.mark.integration`):
        write a real file to a `tmp_path` fixture directory; read it back and compare bytes;
        verify that write to nonexistent subdirectory creates it; verify `FileNotFoundError`
        on read of nonexistent path.
      - `test_magic_mime_validator.py` (`@pytest.mark.integration`):
        load a real 1-byte PDF magic sequence (`%PDF`) → assert detected as `application/pdf`;
        load a real PNG header → assert `image/png`; load a raw ELF binary header → assert
        `application/x-executable` (confirming blocklist would catch it).

---

## Group 5 — Driving adapter: HTTP router

- [x] Implement `adapters/driving/http_attachments.py`:
      `AttachmentsConfig` (frozen dataclass with `upload_rate_limit_per_minute: int`).
      Factory `make_attachments_router(upload_attachment, list_attachments, download_attachment, config, limiter, auth_dependency) -> APIRouter`.
      Three route functions:
      - `POST /{public_id}/attachments`: reads `UploadFile`, checks `Content-Length` header
        for fast-fail before body read, calls `upload_attachment`, returns 201.
        Rate-limited via `limiter`. Catches `IncidentNotFound` → 404, `FileTooLarge` → 413,
        `MimeNotAllowed` → 415, `TooManyAttachments` → 409.
      - `GET /{public_id}/attachments`: calls `list_attachments`, returns 200 with array.
        Catches `IncidentNotFound` → 404.
      - `GET /{public_id}/attachments/{attachment_id}/download`: calls `download_attachment`,
        returns `StreamingResponse` with `Content-Type` and `Content-Disposition: attachment`.
        Catches `IncidentNotFound` → 404, `AttachmentNotFound` → 404.
      All Pydantic request/response models defined in the same file with
      `model_config = ConfigDict(extra="forbid")`. Full docstrings.
- [x] Define `AttachmentMetadataResponse` (Pydantic BaseModel): `id`, `filename_original`,
      `mime_type`, `size_bytes`, `uploaded_by`, `uploaded_at`. Serialised as camelCase
      only if the rest of the API does so — otherwise snake_case (follow existing slice
      conventions observed in `incident-intake`).

---

## Group 6 — Alembic migration

- [x] Create `backend/alembic/versions/<timestamp>_add_attachment_table.py`.
      Migration adds the `attachment` table exactly as specified in `design.md` DDL section.
      Downgrade drops the table. Include CHECK constraint `size_bytes > 0`.
      Include indexes `idx_attachment_incident_id` and `idx_attachment_uploaded_at`.
      Verify migration runs cleanly against a local Postgres instance:
      `uv run alembic upgrade head` then `uv run alembic downgrade -1`.

---

## Group 7 — Acceptance test

- [x] Create `backend/tests/acceptance/test_attachments_acceptance.py`.
      Module docstring: `Covers: PRD-013.`
      Marker: `@pytest.mark.acceptance`.
      Tests use fakes for all driven adapters (no real DB or FS required for acceptance layer).
      Minimum coverage:
      - `test_upload_pdf_happy_path` — 201, metadata in response, audit event recorded.
      - `test_upload_requires_jwt` — 401 without token.
      - `test_upload_file_too_large` — 413 for 11 MB file.
      - `test_upload_executable_mime_rejected` — 415 for ELF binary.
      - `test_upload_count_limit` — 409 on 6th upload.
      - `test_upload_unknown_incident` — 404.
      - `test_list_attachments_scoped` — list returns only incident's own attachments.
      - `test_download_happy_path` — 200, correct bytes, Content-Disposition header.
      - `test_download_idor_returns_404` — wrong incident_id returns 404 not 403.
      - `test_download_not_found` — 404 for nonexistent attachment.

---

## Group 8 — BDD feature file (run after Group 5)

- [x] Run `/bdd-from-spec slice-attachments` to translate
      `openspec/changes/slice-attachments/specs/attachments.md` into
      `backend/tests/bdd/features/attachments.feature` and generate step-definition stubs
      under `backend/tests/bdd/steps/attachments_steps.py`.
- [x] Complete all step definitions so that `uv run pytest -m bdd -k attachments` passes.
      Every `@PRD-013` tagged scenario must have a passing step definition before this
      change can be archived.

---

## Group 9 — PRD drift fix (prd-keeper action)

- [x] In `backend/tests/acceptance/test_incident_intake_acceptance.py` module docstring,
      replace `PRD-013` with `PRD-012` in the `Covers:` line.
      Final `Covers:` line must read:
      `Covers: PRD-001, PRD-002, PRD-003, PRD-004, PRD-005, PRD-012, PRD-016, PRD-017,`
      `        PRD-022, PRD-029, PRD-030, PRD-031, PRD-032.`
- [x] Run `uv run python scripts/check_acceptance_coverage.py` and confirm:
      - PRD-013 is no longer covered by intake acceptance test.
      - PRD-013 is now covered by `test_attachments_acceptance.py`.
      - PRD-012 is now correctly attributed to intake acceptance test.
      - No orphans or dangling references remain.

---

## Group 10 — Architecture and lint gates

- [x] Run `uv run pytest -m architecture` — must pass with zero violations.
      Specifically verify:
      - `slices/attachments` does NOT import from any other slice.
      - `slices/attachments` does NOT import from `naruszenia.app`.
      - Within `slices/attachments`: `adapters` only imports from `application`; `application`
        only imports from `domain`; `domain` imports nothing from the slice tree.
- [x] Run `uv run lint-imports` — must pass.
- [x] Run `uv run mypy --strict src/naruszenia/slices/attachments/` — zero errors.
- [x] Run `uv run ruff check src/naruszenia/slices/attachments/ && uv run ruff format --check src/naruszenia/slices/attachments/` — zero errors.

---

## Definition of Done

This change is complete when ALL of the following are true:

1. All tasks above are checked.
2. `uv run pytest -m architecture` passes (zero violations).
3. `uv run pytest -m bdd -k attachments` passes (all 15 scenarios green).
4. `uv run pytest -m acceptance -k attachments` passes.
5. `uv run pytest -m integration -k attachment` passes (real file + real DB queries).
6. `uv run python scripts/check_acceptance_coverage.py` reports no orphans or dangling refs.
7. `uv run mypy --strict src/naruszenia/slices/attachments/` reports zero errors.
8. PRD drift (PRD-013 → PRD-012 in intake acceptance test) is resolved.
