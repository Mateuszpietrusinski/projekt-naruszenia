"""Audit event value object, event-type enum, and ``AuditLog`` Protocol.

Slices construct an :class:`AuditEntry` and pass it to an :class:`AuditLog`
implementation provided by the composition root. The Protocol declares
exactly one method (``append``) — Interface Segregation in action.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Protocol
from uuid import UUID

from naruszenia.kernel.shared_kernel.types import IncidentId, UserId

__all__ = ["AuditEntry", "AuditEventType", "AuditLog"]


class AuditEventType(StrEnum):
    """Closed set of events writable to the audit log.

    Slices use these constants — never raw string literals — so that a rename
    is a single-point change and mypy catches typos.
    """

    INCIDENT_CREATED = "INCIDENT_CREATED"
    INCIDENT_UPDATED = "INCIDENT_UPDATED"
    STATUS_CHANGED = "STATUS_CHANGED"
    NOTE_ADDED = "NOTE_ADDED"
    ATTACHMENT_UPLOADED = "ATTACHMENT_UPLOADED"
    ADMIN_LOGIN = "ADMIN_LOGIN"
    ADMIN_LOGIN_FAILED = "ADMIN_LOGIN_FAILED"
    ADMIN_LOGOUT = "ADMIN_LOGOUT"
    EXPORT_CSV = "EXPORT_CSV"
    EXPORT_PDF = "EXPORT_PDF"
    IP_ANONYMISED = "IP_ANONYMISED"
    ARCHIVAL_DELETION = "ARCHIVAL_DELETION"
    # chore-quality-pass P1.5 + P1.6: first-class event types for the
    # retention-erasure pass and attachment downloads.
    ATTACHMENT_DOWNLOADED = "ATTACHMENT_DOWNLOADED"
    ARCHIVAL_PERSONAL_DATA_ERASED = "ARCHIVAL_PERSONAL_DATA_ERASED"
    # chore-quality-pass P1.8: first-class event types for the soft-hide
    # audit fan-out so auditors can query
    # ``WHERE event_type = 'ATTACHMENT_HIDDEN'`` directly.
    ATTACHMENT_HIDDEN = "ATTACHMENT_HIDDEN"
    ATTACHMENT_UNHIDDEN = "ATTACHMENT_UNHIDDEN"


def _utc_now() -> datetime:
    """Return the current UTC instant. Factored out for deterministic tests."""
    return datetime.now(tz=UTC)


@dataclass(frozen=True)
class AuditEntry:
    """Immutable record of a single audit-log entry.

    Constructed by use cases before they call :meth:`AuditLog.append`. The
    ``id`` is assigned at construction so the caller can reference it; the
    adapter persists whatever ``id`` and ``occurred_at`` are on the entry.

    Attributes:
        event_type: One of :class:`AuditEventType`.
        incident_id: Optional incident reference. ``None`` for non-incident
            events such as ``ADMIN_LOGIN``.
        actor_id: Optional acting admin user. ``None`` for system events.
        actor_ip: Optional client IP address (string form).
        payload: Arbitrary JSON-serialisable extra context.
        id: UUIDv4 assigned at construction.
        occurred_at: Timezone-aware UTC timestamp at construction time.
    """

    event_type: AuditEventType
    incident_id: IncidentId | None = None
    actor_id: UserId | None = None
    actor_ip: str | None = None
    payload: dict[str, Any] | None = None
    id: UUID = field(default_factory=uuid.uuid4)
    occurred_at: datetime = field(default_factory=_utc_now)


class AuditLog(Protocol):
    """Driven port: what slices call to persist an audit event.

    The implementer must write the row in the same database transaction as the
    surrounding business operation — atomicity is the caller's responsibility
    (the caller owns the session). Implementations MUST NOT swallow exceptions.
    """

    async def append(self, entry: AuditEntry) -> None:
        """Persist ``entry`` to the audit store.

        Raises:
            Exception: any backend-specific error must propagate so the
                enclosing transaction can roll back. Implementations MUST NOT
                swallow exceptions.
        """
        ...
