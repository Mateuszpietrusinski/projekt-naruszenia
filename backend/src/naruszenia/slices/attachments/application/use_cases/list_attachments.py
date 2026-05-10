"""List-attachments use case.

Returns metadata for every attachment scoped to an incident. Hidden
attachments are excluded by default (PRD-036); the caller may opt in to
``include_hidden=True`` for audit purposes.

No audit event is written — listing is a routine read and bulk-logging it
would dilute the value of the audit trail. Downloads (individual access)
are audit-logged via :class:`DownloadAttachment`.
"""

from __future__ import annotations

from naruszenia.slices.attachments.application.ports.driven import (
    AttachmentRepository,
    IncidentLookup,
)
from naruszenia.slices.attachments.application.ports.driving import ListAttachments
from naruszenia.slices.attachments.domain.exceptions import IncidentNotFound
from naruszenia.slices.attachments.domain.value_objects import AttachmentMetadata

__all__ = ["make_list_attachments"]


def make_list_attachments(
    *,
    repo: AttachmentRepository,
    incidents: IncidentLookup,
) -> ListAttachments:
    """Build the :class:`ListAttachments` driving callable.

    Args:
        repo: Driven port reading attachment rows.
        incidents: Driven port resolving ``public_id`` → :data:`IncidentId`.

    Returns:
        Async callable conforming to :class:`ListAttachments`.
    """

    async def _list(
        incident_public_id: str, *, include_hidden: bool = False
    ) -> list[AttachmentMetadata]:
        """Return metadata projections for the incident's attachments."""
        incident_id = await incidents.get_incident_id(incident_public_id)
        if incident_id is None:
            raise IncidentNotFound(f"No incident with public_id {incident_public_id!r}")

        rows = await repo.list_by_incident(incident_id, include_hidden=include_hidden)
        return [
            AttachmentMetadata(
                id=row.id,
                filename_original=row.filename_original,
                mime_type=row.mime_type,
                size_bytes=row.size_bytes,
                uploaded_by=row.uploaded_by,
                uploaded_at=row.uploaded_at,
                is_hidden=row.is_hidden,
            )
            for row in rows
        ]

    return _list
