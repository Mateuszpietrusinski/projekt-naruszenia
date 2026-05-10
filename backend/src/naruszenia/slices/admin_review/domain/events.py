"""Domain events for the admin-review slice.

Both events are slice-local — no other slice subscribes. Kept here so the
write path is auditable and a future cross-slice consumer (e.g. a
notifications slice) can pick them up by registering on the kernel ``EventBus``
without touching this slice.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

__all__ = ["IncidentNoteAdded", "IncidentStatusChanged"]


@dataclass(frozen=True)
class IncidentStatusChanged:
    """Emitted when an admin transitions an incident to a new status.

    Carries the incident identity, the from/to statuses, the acting admin's
    UUID, and the change timestamp. Published locally; no current subscriber.
    """

    incident_id: uuid.UUID
    public_id: str
    old_status: str
    new_status: str
    changed_by: uuid.UUID
    changed_at: datetime


@dataclass(frozen=True)
class IncidentNoteAdded:
    """Emitted when an admin appends an internal note to an incident.

    The note text is verbatim from the PATCH body; the audit-event row holds
    the same text. Reporter-facing responses never include this event.
    """

    incident_id: uuid.UUID
    public_id: str
    note_text: str
    added_by: uuid.UUID
    added_at: datetime
