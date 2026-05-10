"""Entities for the attachments slice.

Single root entity — :class:`Attachment` — representing one file attached
to a breach incident. Frozen for value-equality semantics; the
:class:`AttachmentRepository` returns new copies for mutations such as
``is_hidden`` flips.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from naruszenia.kernel.shared_kernel.types import (
    AttachmentId,
    IncidentId,
    Timestamp,
    UserId,
)

__all__ = ["Attachment"]


@dataclass(frozen=True)
class Attachment:
    """One file attached to an incident by an admin.

    Stores metadata only; the bytes live in :class:`FileStorage` keyed by
    ``filename_stored``. ``filename_stored`` is always
    ``"<uuid4>.<safe_ext>"`` — never the original name — so the storage
    path is fully under our control and path-traversal attacks via crafted
    filenames are impossible.

    Attributes:
        id: Stable opaque id (UUIDv4).
        incident_id: Internal :data:`IncidentId` of the parent incident.
        filename_original: Filename supplied by the admin's client.
        filename_stored: Filesystem path component, ``"<uuid4>.<ext>"``.
        mime_type: MIME type detected by :class:`MimeValidator`.
        size_bytes: Byte size of the stored payload.
        uploaded_by: Admin user id. ``None`` if the admin has been deleted
            (FK ``ON DELETE SET NULL``).
        uploaded_at: UTC timestamp of the upload.
        is_hidden: Soft-hide flag (PRD-036). When ``True`` the attachment
            is excluded from default list responses but still queryable
            with ``?include_hidden=true`` for audit.
    """

    id: AttachmentId
    incident_id: IncidentId
    filename_original: str
    filename_stored: str
    mime_type: str
    size_bytes: int
    uploaded_by: UserId | None
    uploaded_at: Timestamp
    is_hidden: bool = False

    def hidden(self, is_hidden: bool) -> Attachment:
        """Return a copy with the ``is_hidden`` flag set to ``is_hidden``.

        The frozen dataclass cannot mutate; callers persist the returned
        copy via :meth:`AttachmentRepository.update_hidden`.
        """
        return replace(self, is_hidden=is_hidden)
