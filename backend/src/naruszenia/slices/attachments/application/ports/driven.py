"""Driven (outbound) Protocols.

The use case depends only on these Protocols. Concrete adapters live in
``adapters/driven/`` and are wired by the composition root. Tests
substitute in-memory fakes that satisfy the Protocols structurally.
"""

from __future__ import annotations

from typing import Protocol

from naruszenia.kernel.shared_kernel.types import (
    AttachmentId,
    IncidentId,
    Timestamp,
)
from naruszenia.slices.attachments.domain.entities import Attachment

__all__ = [
    "AttachmentRepository",
    "Clock",
    "FileStorage",
    "IncidentLookup",
    "MimeValidator",
]


class AttachmentRepository(Protocol):
    """Persistence contract for attachment rows.

    All read methods are scoped to ``(attachment_id, incident_id)`` pairs
    so cross-incident IDOR returns ``None`` (the HTTP adapter then maps
    that to ``404``).
    """

    async def save(self, attachment: Attachment) -> None:
        """Insert one new attachment row."""
        ...

    async def list_by_incident(
        self,
        incident_id: IncidentId,
        *,
        include_hidden: bool = False,
    ) -> list[Attachment]:
        """Return all attachments for ``incident_id`` in upload order.

        When ``include_hidden`` is ``False`` (default) rows with
        ``is_hidden=True`` are filtered out at the SQL level.
        """
        ...

    async def get(
        self,
        attachment_id: AttachmentId,
        incident_id: IncidentId,
    ) -> Attachment | None:
        """Return the attachment iff it belongs to ``incident_id``; else ``None``.

        IDOR-safe: passing a real ``attachment_id`` with the wrong
        ``incident_id`` returns ``None``.
        """
        ...

    async def count_by_incident(self, incident_id: IncidentId) -> int:
        """Return the total attachment count for ``incident_id``.

        Counts hidden rows as well — hidden attachments still occupy a
        slot against :attr:`UploadConstraints.max_files_per_incident`.
        """
        ...

    async def update_hidden(
        self,
        attachment_id: AttachmentId,
        incident_id: IncidentId,
        is_hidden: bool,
    ) -> Attachment | None:
        """Set ``is_hidden`` on a scoped attachment and return the updated row.

        Returns ``None`` when the attachment does not belong to the
        incident (IDOR-safe).
        """
        ...


class FileStorage(Protocol):
    """Binary storage contract.

    Implementations may write to a local directory (v1) or to S3 (future).
    The use case is agnostic to the backing store.
    """

    async def write(self, path: str, data: bytes) -> None:
        """Store ``data`` at ``path``; raise on I/O failure."""
        ...

    async def read(self, path: str) -> bytes:
        """Return the bytes previously written under ``path``."""
        ...


class MimeValidator(Protocol):
    """Magic-byte MIME detector.

    Implementations MUST NOT trust the Content-Type header — only the
    file bytes. ``python-magic`` is the canonical implementation; tests
    use a fake validator that returns a configured string.
    """

    def detect(self, data: bytes) -> str:
        """Return the MIME type detected from ``data``'s leading bytes."""
        ...


class Clock(Protocol):
    """UTC clock for deterministic tests."""

    def now(self) -> Timestamp:
        """Return the current UTC timestamp."""
        ...


class IncidentLookup(Protocol):
    """Resolve a public id to an internal :data:`IncidentId`.

    The attachments slice does not import the intake slice; the
    composition root wires this Protocol to the intake repository's
    lookup-by-public-id method.
    """

    async def get_incident_id(self, public_id: str) -> IncidentId | None:
        """Return the internal id for ``public_id`` or ``None`` if absent."""
        ...
