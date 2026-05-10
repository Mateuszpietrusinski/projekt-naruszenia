"""Driving (inbound) Protocols.

Each Protocol describes one user-facing capability. The HTTP adapter
calls these; tests substitute fakes.
"""

from __future__ import annotations

from typing import Protocol

from naruszenia.kernel.shared_kernel.types import AttachmentId, UserId
from naruszenia.slices.attachments.domain.value_objects import (
    AttachmentMetadata,
    UploadRequest,
)

__all__ = [
    "DownloadAttachment",
    "DownloadResult",
    "HideAttachment",
    "ListAttachments",
    "UploadAttachment",
]


class UploadAttachment(Protocol):
    """Driving port: persist an uploaded file and return its metadata.

    Validates against :class:`UploadConstraints`, runs MIME detection on
    the raw bytes, writes the body via :class:`FileStorage`, persists the
    row via :class:`AttachmentRepository`, and emits one
    :class:`AttachmentUploaded` audit event in the same transaction.
    """

    async def __call__(self, request: UploadRequest) -> AttachmentMetadata:
        """Run the upload-attachment use case and return saved metadata."""
        ...


class ListAttachments(Protocol):
    """Driving port: return metadata for one incident's attachments.

    By default hidden attachments (``is_hidden=True``) are excluded; the
    caller may set ``include_hidden=True`` to retrieve them for audit.
    Returned items are scoped strictly to the requested incident — IDOR
    protection happens in the use case, not the HTTP layer.
    """

    async def __call__(
        self, incident_public_id: str, *, include_hidden: bool = False
    ) -> list[AttachmentMetadata]:
        """Return ordered list of attachment metadata for an incident."""
        ...


class DownloadResult(Protocol):
    """Tuple-shape returned by :class:`DownloadAttachment`.

    Kept as a Protocol so callers can destructure ``result.bytes`` and
    ``result.mime_type`` without importing a concrete dataclass.
    Read-only attributes — implementations are frozen dataclasses.
    """

    @property
    def bytes(self) -> bytes:
        """Return the raw file bytes."""
        ...

    @property
    def mime_type(self) -> str:
        """Return the detected MIME type."""
        ...

    @property
    def filename_original(self) -> str:
        """Return the original client-supplied filename."""
        ...


class DownloadAttachment(Protocol):
    """Driving port: stream the bytes of one attachment.

    Resolves ``incident_public_id`` to an :data:`IncidentId`, fetches the
    attachment scoped to that incident (IDOR-safe), reads bytes via
    :class:`FileStorage`, and emits one ``AttachmentDownloaded`` audit
    event. Returns the bytes, the detected MIME type, and the original
    filename so the HTTP adapter can set ``Content-Disposition``.
    """

    async def __call__(
        self,
        incident_public_id: str,
        attachment_id: AttachmentId,
        actor_id: UserId,
        actor_ip: str,
    ) -> DownloadResult:
        """Return ``DownloadResult`` for the requested attachment."""
        ...


class HideAttachment(Protocol):
    """Driving port: flip the soft-hide flag on an attachment (PRD-036).

    Idempotent — calling with ``is_hidden=True`` on an already-hidden
    attachment is a no-op but still writes an audit event so the
    operation is traceable. Returns the updated metadata.
    """

    async def __call__(
        self,
        incident_public_id: str,
        attachment_id: AttachmentId,
        is_hidden: bool,
        actor_id: UserId,
        actor_ip: str,
    ) -> AttachmentMetadata:
        """Set ``is_hidden`` on the attachment and return updated metadata."""
        ...
