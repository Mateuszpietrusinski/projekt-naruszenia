"""Hide-attachment use case (PRD-036).

Toggles :attr:`Attachment.is_hidden`. The persisted row is updated by the
repository; the use case emits either
:attr:`AuditEventType.ATTACHMENT_HIDDEN` or
:attr:`AuditEventType.ATTACHMENT_UNHIDDEN` as first-class event types
(chore-quality-pass P1.8). Auditors can therefore query
``WHERE event_type = 'ATTACHMENT_HIDDEN'`` directly without inspecting
``payload.kind``.

Idempotent: setting ``is_hidden=True`` on an already-hidden row succeeds
and still writes the audit event, so the caller has a record that the
admin re-asserted the state.
"""

from __future__ import annotations

from naruszenia.kernel.observability.audit_event import (
    AuditEntry,
    AuditEventType,
    AuditLog,
)
from naruszenia.kernel.shared_kernel.types import AttachmentId, UserId
from naruszenia.slices.attachments.application.ports.driven import (
    AttachmentRepository,
    IncidentLookup,
)
from naruszenia.slices.attachments.application.ports.driving import HideAttachment
from naruszenia.slices.attachments.domain.exceptions import (
    AttachmentNotFound,
    IncidentNotFound,
)
from naruszenia.slices.attachments.domain.value_objects import AttachmentMetadata

__all__ = ["make_hide_attachment"]


def make_hide_attachment(
    *,
    repo: AttachmentRepository,
    audit_log: AuditLog,
    incidents: IncidentLookup,
) -> HideAttachment:
    """Build the :class:`HideAttachment` driving callable."""

    async def hide(
        incident_public_id: str,
        attachment_id: AttachmentId,
        is_hidden: bool,
        actor_id: UserId,
        actor_ip: str,
    ) -> AttachmentMetadata:
        """Update ``is_hidden`` on the scoped attachment; write audit event."""
        incident_id = await incidents.get_incident_id(incident_public_id)
        if incident_id is None:
            raise IncidentNotFound(f"No incident with public_id {incident_public_id!r}")

        updated = await repo.update_hidden(attachment_id, incident_id, is_hidden)
        if updated is None:
            raise AttachmentNotFound(
                f"Attachment {attachment_id} not found for incident {incident_public_id!r}"
            )

        event_type = (
            AuditEventType.ATTACHMENT_HIDDEN if is_hidden else AuditEventType.ATTACHMENT_UNHIDDEN
        )
        await audit_log.append(
            AuditEntry(
                event_type=event_type,
                incident_id=incident_id,
                actor_id=actor_id,
                actor_ip=actor_ip,
                payload={
                    "attachment_id": str(attachment_id),
                    "filename_original": updated.filename_original,
                    "incident_public_id": incident_public_id,
                },
            )
        )

        return AttachmentMetadata(
            id=updated.id,
            filename_original=updated.filename_original,
            mime_type=updated.mime_type,
            size_bytes=updated.size_bytes,
            uploaded_by=updated.uploaded_by,
            uploaded_at=updated.uploaded_at,
            is_hidden=updated.is_hidden,
        )

    return hide
