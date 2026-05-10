"""Slice-local domain events.

Four events: ``AttachmentUploaded``, ``AttachmentDownloaded``,
``AttachmentHidden``, ``AttachmentUnhidden``. Each extends the kernel
:class:`DomainEvent` marker as a frozen dataclass — the only inheritance
the architectural tests allow for events.
"""

from __future__ import annotations

from dataclasses import dataclass

from naruszenia.kernel.shared_kernel.events import DomainEvent
from naruszenia.kernel.shared_kernel.types import (
    AttachmentId,
    IncidentId,
    Timestamp,
    UserId,
)

__all__ = [
    "AttachmentDownloaded",
    "AttachmentHidden",
    "AttachmentUnhidden",
    "AttachmentUploaded",
]


@dataclass(frozen=True)
class AttachmentUploaded(DomainEvent):
    """Emitted after a successful upload — bytes stored, row persisted."""

    attachment_id: AttachmentId
    incident_id: IncidentId
    actor_id: UserId
    filename_original: str
    mime_type: str
    size_bytes: int
    occurred_at: Timestamp


@dataclass(frozen=True)
class AttachmentDownloaded(DomainEvent):
    """Emitted after a successful admin download (bytes streamed)."""

    attachment_id: AttachmentId
    incident_id: IncidentId
    actor_id: UserId
    filename_original: str
    occurred_at: Timestamp


@dataclass(frozen=True)
class AttachmentHidden(DomainEvent):
    """Emitted when an admin sets ``is_hidden=True`` via PATCH (PRD-036)."""

    attachment_id: AttachmentId
    incident_id: IncidentId
    actor_id: UserId
    filename_original: str
    occurred_at: Timestamp


@dataclass(frozen=True)
class AttachmentUnhidden(DomainEvent):
    """Emitted when an admin sets ``is_hidden=False`` via PATCH (PRD-036)."""

    attachment_id: AttachmentId
    incident_id: IncidentId
    actor_id: UserId
    filename_original: str
    occurred_at: Timestamp
