"""Download-attachment use case.

Resolves the public id, fetches the attachment scoped to that incident
(IDOR-safe), reads bytes via :class:`FileStorage`, and emits one
``AuditEventType.ATTACHMENT_DOWNLOADED`` audit event before returning
(chore-quality-pass P1.6 / design §D5: this is now a first-class
enum value rather than ``INCIDENT_UPDATED + payload.kind``).
"""

from __future__ import annotations

from dataclasses import dataclass

from naruszenia.kernel.observability.audit_event import (
    AuditEntry,
    AuditEventType,
    AuditLog,
)
from naruszenia.kernel.shared_kernel.types import AttachmentId, UserId
from naruszenia.slices.attachments.application.ports.driven import (
    AttachmentRepository,
    FileStorage,
    IncidentLookup,
)
from naruszenia.slices.attachments.application.ports.driving import (
    DownloadAttachment,
    DownloadResult,
)
from naruszenia.slices.attachments.domain.exceptions import (
    AttachmentNotFound,
    IncidentNotFound,
)

__all__ = ["make_download_attachment"]


@dataclass(frozen=True)
class _DownloadResultImpl:
    """Concrete tuple returned by the use case.

    Satisfies :class:`DownloadResult` structurally — no inheritance, the
    Protocol check is structural.
    """

    bytes: bytes
    mime_type: str
    filename_original: str


def make_download_attachment(
    *,
    repo: AttachmentRepository,
    storage: FileStorage,
    audit_log: AuditLog,
    incidents: IncidentLookup,
) -> DownloadAttachment:
    """Build the :class:`DownloadAttachment` driving callable."""

    async def download(
        incident_public_id: str,
        attachment_id: AttachmentId,
        actor_id: UserId,
        actor_ip: str,
    ) -> DownloadResult:
        """Return bytes + MIME for a scoped attachment; write audit event."""
        incident_id = await incidents.get_incident_id(incident_public_id)
        if incident_id is None:
            raise IncidentNotFound(f"No incident with public_id {incident_public_id!r}")

        attachment = await repo.get(attachment_id, incident_id)
        if attachment is None:
            raise AttachmentNotFound(
                f"Attachment {attachment_id} not found for incident {incident_public_id!r}"
            )

        body = await storage.read(attachment.filename_stored)

        await audit_log.append(
            AuditEntry(
                event_type=AuditEventType.ATTACHMENT_DOWNLOADED,
                incident_id=incident_id,
                actor_id=actor_id,
                actor_ip=actor_ip,
                payload={
                    "attachment_id": str(attachment_id),
                    "original_filename": attachment.filename_original,
                    "incident_public_id": incident_public_id,
                },
            )
        )

        return _DownloadResultImpl(
            bytes=body,
            mime_type=attachment.mime_type,
            filename_original=attachment.filename_original,
        )

    return download
