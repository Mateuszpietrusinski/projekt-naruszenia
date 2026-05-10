"""Read projection of a single ``audit_event`` row.

Immutable value object returned by the slice's ``AuditEventReader`` port. No
ORM coupling — adapters convert SQLAlchemy rows into this dataclass before
returning to the application layer.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

__all__ = ["AuditEventView"]


@dataclass(frozen=True)
class AuditEventView:
    """Frozen read view of an audit_event row.

    Fields mirror the ``audit_event`` table columns. ``actor_ip`` may be
    ``None`` when the IP has been anonymised (PRD-016) or when the source
    operation was system-triggered. ``incident_id`` and ``actor_id`` are
    nullable because some events (e.g. ADMIN_LOGIN_FAILED, ARCHIVAL_DELETION)
    are not associated with a specific incident or admin.
    """

    id: UUID
    event_type: str
    actor_id: UUID | None
    actor_ip: str | None
    incident_id: UUID | None
    payload: dict[str, Any] | None
    occurred_at: datetime
