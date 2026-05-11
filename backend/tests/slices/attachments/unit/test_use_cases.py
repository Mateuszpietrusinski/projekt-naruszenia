"""Unit tests for the four attachment use cases."""

from __future__ import annotations

import uuid
from typing import cast

import pytest

from naruszenia.kernel.observability.audit_event import AuditEventType
from naruszenia.kernel.shared_kernel.types import AttachmentId, IncidentId
from naruszenia.slices.attachments.application.use_cases.download_attachment import (
    make_download_attachment,
)
from naruszenia.slices.attachments.application.use_cases.hide_attachment import (
    make_hide_attachment,
)
from naruszenia.slices.attachments.application.use_cases.list_attachments import (
    make_list_attachments,
)
from naruszenia.slices.attachments.application.use_cases.upload_attachment import (
    make_upload_attachment,
)
from naruszenia.slices.attachments.domain.exceptions import (
    AttachmentNotFound,
    FileTooLarge,
    IncidentNotFound,
    MimeNotAllowed,
    TooManyAttachments,
)
from naruszenia.slices.attachments.domain.value_objects import (
    UploadConstraints,
    UploadRequest,
)
from tests.slices.attachments.conftest import (
    FakeAttachmentRepository,
    FakeAuditLog,
    FakeClock,
    FakeFileStorage,
    FakeIncidentLookup,
    FakeMimeValidator,
    make_admin_id,
)

_INCIDENT_ID = cast(IncidentId, uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"))
_PUBLIC_ID = "AHE-2026-042"
_ALLOWED = frozenset(
    {
        "application/pdf",
        "image/png",
        "image/jpeg",
        "text/plain",
        "text/csv",
        "text/x-log",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }
)


def _constraints(**kwargs: object) -> UploadConstraints:
    return UploadConstraints(
        max_size_bytes=int(kwargs.get("max_size_bytes", 10 * 1024 * 1024)),
        allowed_mimes=cast(frozenset[str], kwargs.get("allowed_mimes", _ALLOWED)),
        max_files_per_incident=int(kwargs.get("max_files_per_incident", 5)),
    )


def _build() -> dict[str, object]:
    """Return a freshly assembled fixture bag (repo + storage + …)."""
    return {
        "repo": FakeAttachmentRepository(),
        "storage": FakeFileStorage(),
        "mime": FakeMimeValidator(forced="application/pdf"),
        "audit": FakeAuditLog(),
        "clock": FakeClock(),
        "incidents": FakeIncidentLookup(mapping={_PUBLIC_ID: _INCIDENT_ID}),
    }


@pytest.mark.asyncio
async def test_upload_happy_path_persists_row_and_writes_audit() -> None:
    bag = _build()
    upload = make_upload_attachment(
        repo=bag["repo"],  # type: ignore[arg-type]
        storage=bag["storage"],  # type: ignore[arg-type]
        mime_validator=bag["mime"],  # type: ignore[arg-type]
        audit_log=bag["audit"],  # type: ignore[arg-type]
        clock=bag["clock"],  # type: ignore[arg-type]
        incidents=bag["incidents"],  # type: ignore[arg-type]
        constraints=_constraints(),
    )
    result = await upload(
        UploadRequest(
            incident_public_id=_PUBLIC_ID,
            file_bytes=b"%PDF-1.4 fake",
            filename_original="evidence.pdf",
            mime_hint="application/pdf",
            actor_id=make_admin_id(),
            actor_ip="10.0.0.1",
        )
    )
    repo = cast(FakeAttachmentRepository, bag["repo"])
    audit = cast(FakeAuditLog, bag["audit"])
    storage = cast(FakeFileStorage, bag["storage"])
    assert len(repo.saved) == 1
    assert result.filename_original == "evidence.pdf"
    assert result.mime_type == "application/pdf"
    assert result.size_bytes == len(b"%PDF-1.4 fake")
    assert result.is_hidden is False
    # Audit
    assert len(audit.entries) == 1
    assert audit.entries[0].event_type == AuditEventType.ATTACHMENT_UPLOADED
    # Disk path: <incident_id>/<uuid4>.pdf — never the original filename.
    saved_path = repo.saved[0].filename_stored
    assert "evidence.pdf" not in saved_path
    assert saved_path.endswith(".pdf")
    assert saved_path in storage.blobs


@pytest.mark.asyncio
async def test_upload_size_too_large_raises() -> None:
    bag = _build()
    upload = make_upload_attachment(
        repo=bag["repo"],  # type: ignore[arg-type]
        storage=bag["storage"],  # type: ignore[arg-type]
        mime_validator=bag["mime"],  # type: ignore[arg-type]
        audit_log=bag["audit"],  # type: ignore[arg-type]
        clock=bag["clock"],  # type: ignore[arg-type]
        incidents=bag["incidents"],  # type: ignore[arg-type]
        constraints=_constraints(max_size_bytes=100),
    )
    with pytest.raises(FileTooLarge):
        await upload(
            UploadRequest(
                incident_public_id=_PUBLIC_ID,
                file_bytes=b"x" * 200,
                filename_original="big.pdf",
                mime_hint="application/pdf",
                actor_id=make_admin_id(),
                actor_ip="10.0.0.1",
            )
        )


@pytest.mark.asyncio
async def test_upload_mime_blocked_raises() -> None:
    bag = _build()
    cast(FakeMimeValidator, bag["mime"]).forced = "application/x-executable"
    upload = make_upload_attachment(
        repo=bag["repo"],  # type: ignore[arg-type]
        storage=bag["storage"],  # type: ignore[arg-type]
        mime_validator=bag["mime"],  # type: ignore[arg-type]
        audit_log=bag["audit"],  # type: ignore[arg-type]
        clock=bag["clock"],  # type: ignore[arg-type]
        incidents=bag["incidents"],  # type: ignore[arg-type]
        constraints=_constraints(),
    )
    with pytest.raises(MimeNotAllowed):
        await upload(
            UploadRequest(
                incident_public_id=_PUBLIC_ID,
                file_bytes=b"\x7fELF",
                filename_original="evil.pdf",
                mime_hint="application/pdf",
                actor_id=make_admin_id(),
                actor_ip="10.0.0.1",
            )
        )


@pytest.mark.asyncio
async def test_upload_count_limit_reached_raises() -> None:
    bag = _build()
    repo = cast(FakeAttachmentRepository, bag["repo"])
    # Pre-seed 5 attachments for the incident.
    from naruszenia.slices.attachments.domain.entities import Attachment

    for _ in range(5):
        repo.saved.append(
            Attachment(
                id=cast(AttachmentId, uuid.uuid4()),
                incident_id=_INCIDENT_ID,
                filename_original="x.pdf",
                filename_stored="x.pdf",
                mime_type="application/pdf",
                size_bytes=10,
                uploaded_by=make_admin_id(),
                uploaded_at=bag["clock"].now(),  # type: ignore[union-attr]
            )
        )
    upload = make_upload_attachment(
        repo=bag["repo"],  # type: ignore[arg-type]
        storage=bag["storage"],  # type: ignore[arg-type]
        mime_validator=bag["mime"],  # type: ignore[arg-type]
        audit_log=bag["audit"],  # type: ignore[arg-type]
        clock=bag["clock"],  # type: ignore[arg-type]
        incidents=bag["incidents"],  # type: ignore[arg-type]
        constraints=_constraints(max_files_per_incident=5),
    )
    with pytest.raises(TooManyAttachments):
        await upload(
            UploadRequest(
                incident_public_id=_PUBLIC_ID,
                file_bytes=b"%PDF",
                filename_original="extra.pdf",
                mime_hint="application/pdf",
                actor_id=make_admin_id(),
                actor_ip="10.0.0.1",
            )
        )


@pytest.mark.asyncio
async def test_upload_unknown_incident_raises() -> None:
    bag = _build()
    cast(FakeIncidentLookup, bag["incidents"]).mapping = {}
    upload = make_upload_attachment(
        repo=bag["repo"],  # type: ignore[arg-type]
        storage=bag["storage"],  # type: ignore[arg-type]
        mime_validator=bag["mime"],  # type: ignore[arg-type]
        audit_log=bag["audit"],  # type: ignore[arg-type]
        clock=bag["clock"],  # type: ignore[arg-type]
        incidents=bag["incidents"],  # type: ignore[arg-type]
        constraints=_constraints(),
    )
    with pytest.raises(IncidentNotFound):
        await upload(
            UploadRequest(
                incident_public_id="AHE-2026-999",
                file_bytes=b"%PDF",
                filename_original="x.pdf",
                mime_hint="application/pdf",
                actor_id=make_admin_id(),
                actor_ip="10.0.0.1",
            )
        )


@pytest.mark.asyncio
async def test_list_excludes_hidden_by_default() -> None:
    bag = _build()
    repo = cast(FakeAttachmentRepository, bag["repo"])
    from naruszenia.slices.attachments.domain.entities import Attachment

    visible = Attachment(
        id=cast(AttachmentId, uuid.uuid4()),
        incident_id=_INCIDENT_ID,
        filename_original="v.pdf",
        filename_stored="v.pdf",
        mime_type="application/pdf",
        size_bytes=10,
        uploaded_by=make_admin_id(),
        uploaded_at=bag["clock"].now(),  # type: ignore[union-attr]
        is_hidden=False,
    )
    hidden = Attachment(
        id=cast(AttachmentId, uuid.uuid4()),
        incident_id=_INCIDENT_ID,
        filename_original="h.pdf",
        filename_stored="h.pdf",
        mime_type="application/pdf",
        size_bytes=10,
        uploaded_by=make_admin_id(),
        uploaded_at=bag["clock"].now(),  # type: ignore[union-attr]
        is_hidden=True,
    )
    repo.saved.extend([visible, hidden])
    list_fn = make_list_attachments(repo=bag["repo"], incidents=bag["incidents"])  # type: ignore[arg-type]
    default_items = await list_fn(_PUBLIC_ID)
    assert {i.filename_original for i in default_items} == {"v.pdf"}
    include_all = await list_fn(_PUBLIC_ID, include_hidden=True)
    assert {i.filename_original for i in include_all} == {"v.pdf", "h.pdf"}


@pytest.mark.asyncio
async def test_download_returns_bytes_and_writes_audit() -> None:
    bag = _build()
    upload = make_upload_attachment(
        repo=bag["repo"],  # type: ignore[arg-type]
        storage=bag["storage"],  # type: ignore[arg-type]
        mime_validator=bag["mime"],  # type: ignore[arg-type]
        audit_log=bag["audit"],  # type: ignore[arg-type]
        clock=bag["clock"],  # type: ignore[arg-type]
        incidents=bag["incidents"],  # type: ignore[arg-type]
        constraints=_constraints(),
    )
    uploaded = await upload(
        UploadRequest(
            incident_public_id=_PUBLIC_ID,
            file_bytes=b"%PDF-1.4 bytes",
            filename_original="r.pdf",
            mime_hint="application/pdf",
            actor_id=make_admin_id(),
            actor_ip="10.0.0.1",
        )
    )
    audit = cast(FakeAuditLog, bag["audit"])
    audit.entries.clear()
    download = make_download_attachment(
        repo=bag["repo"],  # type: ignore[arg-type]
        storage=bag["storage"],  # type: ignore[arg-type]
        audit_log=bag["audit"],  # type: ignore[arg-type]
        incidents=bag["incidents"],  # type: ignore[arg-type]
    )
    result = await download(_PUBLIC_ID, uploaded.id, make_admin_id(), "10.0.0.1")
    assert result.bytes == b"%PDF-1.4 bytes"
    assert result.mime_type == "application/pdf"
    assert result.filename_original == "r.pdf"
    # Audit: chore-quality-pass P1.6 promoted ``ATTACHMENT_DOWNLOADED`` to a
    # first-class ``AuditEventType``; payload carries the attachment id and
    # the original filename for the timeline UI.
    assert len(audit.entries) == 1
    entry = audit.entries[0]
    assert entry.event_type.value == "ATTACHMENT_DOWNLOADED"
    payload = entry.payload or {}
    assert payload.get("attachment_id")
    assert payload.get("original_filename") == "r.pdf"
    assert "kind" not in payload


@pytest.mark.asyncio
async def test_download_cross_incident_returns_not_found() -> None:
    bag = _build()
    # Upload to incident A
    upload = make_upload_attachment(
        repo=bag["repo"],  # type: ignore[arg-type]
        storage=bag["storage"],  # type: ignore[arg-type]
        mime_validator=bag["mime"],  # type: ignore[arg-type]
        audit_log=bag["audit"],  # type: ignore[arg-type]
        clock=bag["clock"],  # type: ignore[arg-type]
        incidents=bag["incidents"],  # type: ignore[arg-type]
        constraints=_constraints(),
    )
    uploaded = await upload(
        UploadRequest(
            incident_public_id=_PUBLIC_ID,
            file_bytes=b"%PDF",
            filename_original="a.pdf",
            mime_hint="application/pdf",
            actor_id=make_admin_id(),
            actor_ip="10.0.0.1",
        )
    )
    # Register a SECOND incident in the lookup, then try to download from it
    other_id = cast(IncidentId, uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"))
    cast(FakeIncidentLookup, bag["incidents"]).mapping["AHE-2026-099"] = other_id
    download = make_download_attachment(
        repo=bag["repo"],  # type: ignore[arg-type]
        storage=bag["storage"],  # type: ignore[arg-type]
        audit_log=bag["audit"],  # type: ignore[arg-type]
        incidents=bag["incidents"],  # type: ignore[arg-type]
    )
    with pytest.raises(AttachmentNotFound):
        await download("AHE-2026-099", uploaded.id, make_admin_id(), "10.0.0.1")


@pytest.mark.asyncio
async def test_hide_attachment_toggles_and_emits_event() -> None:
    bag = _build()
    upload = make_upload_attachment(
        repo=bag["repo"],  # type: ignore[arg-type]
        storage=bag["storage"],  # type: ignore[arg-type]
        mime_validator=bag["mime"],  # type: ignore[arg-type]
        audit_log=bag["audit"],  # type: ignore[arg-type]
        clock=bag["clock"],  # type: ignore[arg-type]
        incidents=bag["incidents"],  # type: ignore[arg-type]
        constraints=_constraints(),
    )
    uploaded = await upload(
        UploadRequest(
            incident_public_id=_PUBLIC_ID,
            file_bytes=b"%PDF",
            filename_original="h.pdf",
            mime_hint="application/pdf",
            actor_id=make_admin_id(),
            actor_ip="10.0.0.1",
        )
    )
    cast(FakeAuditLog, bag["audit"]).entries.clear()
    hide = make_hide_attachment(
        repo=bag["repo"],  # type: ignore[arg-type]
        audit_log=bag["audit"],  # type: ignore[arg-type]
        incidents=bag["incidents"],  # type: ignore[arg-type]
    )
    hidden = await hide(_PUBLIC_ID, uploaded.id, True, make_admin_id(), "10.0.0.1")
    assert hidden.is_hidden is True
    entry = cast(FakeAuditLog, bag["audit"]).entries[-1]
    # chore-quality-pass P1.8: first-class event_type, no more payload.kind.
    assert entry.event_type == AuditEventType.ATTACHMENT_HIDDEN
    assert "kind" not in (entry.payload or {})
    # Unhide.
    unhidden = await hide(_PUBLIC_ID, uploaded.id, False, make_admin_id(), "10.0.0.1")
    assert unhidden.is_hidden is False
    entry = cast(FakeAuditLog, bag["audit"]).entries[-1]
    assert entry.event_type == AuditEventType.ATTACHMENT_UNHIDDEN
    assert "kind" not in (entry.payload or {})
