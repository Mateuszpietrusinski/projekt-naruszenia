"""Shared primitives reused across slices: opaque IDs, timestamps, events bus."""

from naruszenia.kernel.shared_kernel.events import DomainEvent, EventBus
from naruszenia.kernel.shared_kernel.types import (
    AttachmentId,
    Email,
    IncidentId,
    PublicId,
    Timestamp,
    UserId,
)

__all__ = [
    "AttachmentId",
    "DomainEvent",
    "Email",
    "EventBus",
    "IncidentId",
    "PublicId",
    "Timestamp",
    "UserId",
]
