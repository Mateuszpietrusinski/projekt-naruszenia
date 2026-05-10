"""Upload-attachment use case.

Five steps, all sequential — if any step raises, no partial side effect
remains (storage write only happens after all validations pass):

1. Resolve ``incident_public_id`` to :data:`IncidentId`; ``IncidentNotFound``.
2. Check per-incident count against :attr:`UploadConstraints.max_files_per_incident`.
3. Check size against :attr:`UploadConstraints.max_size_bytes`.
4. Run :class:`MimeValidator` — must be in ``allowed_mimes`` and NOT in ``blocked_mimes``.
5. Write bytes (UUID-renamed); save row; append audit event.

The use case maps ``ATTACHMENT_UPLOADED`` (which exists in the kernel
enum :class:`AuditEventType`) directly. Download/Hide/Unhide events do
not exist in the kernel enum — those use cases map onto
``INCIDENT_UPDATED`` with a ``kind`` field in the audit payload.
"""

from __future__ import annotations

from pathlib import PurePosixPath
from typing import cast
from uuid import uuid4

from naruszenia.kernel.observability.audit_event import (
    AuditEntry,
    AuditEventType,
    AuditLog,
)
from naruszenia.kernel.shared_kernel.types import (
    AttachmentId,
)
from naruszenia.slices.attachments.application.ports.driven import (
    AttachmentRepository,
    Clock,
    FileStorage,
    IncidentLookup,
    MimeValidator,
)
from naruszenia.slices.attachments.application.ports.driving import UploadAttachment
from naruszenia.slices.attachments.domain.entities import Attachment
from naruszenia.slices.attachments.domain.exceptions import (
    FileTooLarge,
    IncidentNotFound,
    MimeNotAllowed,
    TooManyAttachments,
)
from naruszenia.slices.attachments.domain.value_objects import (
    AttachmentMetadata,
    UploadConstraints,
    UploadRequest,
)

__all__ = ["make_upload_attachment"]


_MIME_TO_EXT: dict[str, str] = {
    "application/pdf": "pdf",
    "image/png": "png",
    "image/jpeg": "jpg",
    "text/plain": "txt",
    "text/csv": "csv",
    "text/x-log": "log",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
}


def _ext_for(mime: str) -> str:
    """Return the safe filesystem extension for a detected MIME type.

    Falls back to ``bin`` for any MIME outside :data:`_MIME_TO_EXT`. The
    caller never sees the original filename's extension; this mapping is
    the only source of truth for the on-disk extension.
    """
    return _MIME_TO_EXT.get(mime, "bin")


def make_upload_attachment(
    *,
    repo: AttachmentRepository,
    storage: FileStorage,
    mime_validator: MimeValidator,
    audit_log: AuditLog,
    clock: Clock,
    incidents: IncidentLookup,
    constraints: UploadConstraints,
) -> UploadAttachment:
    """Build the :class:`UploadAttachment` driving callable.

    All collaborators are passed in by the composition root. The factory
    closes over them and returns an async function that runs the full
    validate → write → persist → audit sequence in order.

    Args:
        repo: Driven port persisting attachment rows.
        storage: Driven port writing file bytes.
        mime_validator: Driven port detecting MIME from raw bytes.
        audit_log: Kernel audit log (writes one ``ATTACHMENT_UPLOADED``).
        clock: Driven port supplying UTC ``Timestamp`` values.
        incidents: Driven port resolving public id → :data:`IncidentId`.
        constraints: Immutable size/MIME/count policy.

    Returns:
        Async callable conforming to :class:`UploadAttachment`.
    """

    async def upload(request: UploadRequest) -> AttachmentMetadata:
        """Run the upload-attachment use case for one request."""
        incident_id = await incidents.get_incident_id(request.incident_public_id)
        if incident_id is None:
            raise IncidentNotFound(
                f"No incident with public_id {request.incident_public_id!r}"
            )

        existing = await repo.count_by_incident(incident_id)
        if existing >= constraints.max_files_per_incident:
            raise TooManyAttachments(
                "maximum number of attachments reached for this incident"
            )

        if len(request.file_bytes) > constraints.max_size_bytes:
            raise FileTooLarge(
                f"file size {len(request.file_bytes)} exceeds limit "
                f"{constraints.max_size_bytes}"
            )

        detected_mime = mime_validator.detect(request.file_bytes)
        if (
            detected_mime in constraints.blocked_mimes
            or detected_mime not in constraints.allowed_mimes
        ):
            raise MimeNotAllowed(
                f"detected MIME {detected_mime!r} not in allowed list"
            )

        attachment_id = cast(AttachmentId, uuid4())
        filename_stored = f"{uuid4()}.{_ext_for(detected_mime)}"
        # PurePosixPath keeps cross-platform behaviour predictable for
        # adapters that interpret ``path`` as a POSIX-style relative key.
        storage_path = str(PurePosixPath(str(incident_id)) / filename_stored)

        await storage.write(storage_path, request.file_bytes)

        attachment = Attachment(
            id=attachment_id,
            incident_id=incident_id,
            filename_original=request.filename_original,
            filename_stored=storage_path,
            mime_type=detected_mime,
            size_bytes=len(request.file_bytes),
            uploaded_by=request.actor_id,
            uploaded_at=clock.now(),
            is_hidden=False,
        )
        await repo.save(attachment)
        await audit_log.append(
            AuditEntry(
                event_type=AuditEventType.ATTACHMENT_UPLOADED,
                incident_id=incident_id,
                actor_id=request.actor_id,
                actor_ip=request.actor_ip,
                payload={
                    "attachment_id": str(attachment_id),
                    "filename_original": request.filename_original,
                    "mime_type": detected_mime,
                    "size_bytes": len(request.file_bytes),
                    "incident_public_id": request.incident_public_id,
                },
            )
        )

        return AttachmentMetadata(
            id=attachment_id,
            filename_original=attachment.filename_original,
            mime_type=attachment.mime_type,
            size_bytes=attachment.size_bytes,
            uploaded_by=attachment.uploaded_by,
            uploaded_at=attachment.uploaded_at,
            is_hidden=attachment.is_hidden,
        )

    return upload
