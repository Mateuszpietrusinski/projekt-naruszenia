"""Value objects for the attachments slice.

Three frozen dataclasses describing the inputs and outputs of the
attachment use cases. None of these touch I/O — they exist purely to
type the boundary between the HTTP adapter and the application layer.
"""

from __future__ import annotations

from dataclasses import dataclass

from naruszenia.kernel.shared_kernel.types import (
    AttachmentId,
    Timestamp,
    UserId,
)

__all__ = [
    "AttachmentMetadata",
    "UploadConstraints",
    "UploadRequest",
]


@dataclass(frozen=True)
class AttachmentMetadata:
    """Read projection of an :class:`Attachment` without file bytes.

    Returned by :class:`ListAttachments` (one element per file) and by
    :class:`UploadAttachment` immediately after a successful POST. The
    frontend renders the metadata as a row in the admin panel; bytes are
    fetched separately via the download endpoint.

    Attributes:
        id: Stable :data:`AttachmentId` for this row.
        filename_original: Filename as supplied by the admin's client.
        mime_type: MIME type detected from the file bytes by python-magic.
        size_bytes: Byte size of the file body that was stored.
        uploaded_by: Admin who uploaded the file; ``None`` if that admin
            has since been deleted (FK ON DELETE SET NULL).
        uploaded_at: UTC timestamp of the upload.
        is_hidden: Soft-hide flag (PRD-036). Hidden rows are excluded
            from the default list view; an admin can flip the flag back
            via ``PATCH``.
    """

    id: AttachmentId
    filename_original: str
    mime_type: str
    size_bytes: int
    uploaded_by: UserId | None
    uploaded_at: Timestamp
    is_hidden: bool = False


@dataclass(frozen=True)
class UploadRequest:
    """Aggregate of one inbound upload from the HTTP adapter.

    The HTTP adapter materialises an :class:`UploadRequest` for every
    successful multipart parse and hands it to :class:`UploadAttachment`.
    The ``mime_hint`` is the client-supplied ``Content-Type`` — treated as
    untrusted; the use case re-checks the bytes via :class:`MimeValidator`.

    Attributes:
        incident_public_id: Public id (``AHE-YYYY-NNN``) of the target
            incident — resolved to an internal :data:`IncidentId` by
            :class:`IncidentLookup`.
        file_bytes: Raw bytes of the uploaded file.
        filename_original: Filename as supplied by the admin's client.
        mime_hint: Client-supplied ``Content-Type``. Used only for
            telemetry; MIME enforcement comes from :class:`MimeValidator`.
        actor_id: Authenticated admin user id (from the JWT).
        actor_ip: Client IP recorded in the audit entry.
    """

    incident_public_id: str
    file_bytes: bytes
    filename_original: str
    mime_hint: str
    actor_id: UserId
    actor_ip: str


@dataclass(frozen=True)
class UploadConstraints:
    """Immutable upload policy injected by the composition root.

    Constructed once at app startup from :class:`Settings`. The
    use case checks each request against this policy before touching
    storage. The blocklist applies even when the MIME passes the
    allowed-list check, so a polyglot file claiming to be ``image/png``
    while being detected as ``application/x-executable`` is still rejected.

    Attributes:
        max_size_bytes: Per-file size cap, derived from
            ``Settings.max_attachment_size_mb``.
        allowed_mimes: Closed set of MIME strings accepted by the slice.
        max_files_per_incident: Cap on attachments per incident (PRD-013).
        blocked_mimes: Secondary deny-list for safety; executables, shell
            scripts, etc. Re-checked even when a MIME passes
            ``allowed_mimes``.
    """

    max_size_bytes: int
    allowed_mimes: frozenset[str]
    max_files_per_incident: int = 5
    blocked_mimes: frozenset[str] = frozenset(
        {
            "application/x-executable",
            "application/x-mach-binary",
            "application/x-msdownload",
            "application/x-sh",
            "application/x-shellscript",
            "application/x-python",
            "application/x-python-code",
            "application/x-perl",
            "application/javascript",
            "text/x-shellscript",
            "text/x-python",
        }
    )
