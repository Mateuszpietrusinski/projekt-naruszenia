"""Slice-local domain events for the export slice.

Two events: ``CsvRegisterExported`` is emitted after a successful CSV
streaming export completes; ``UodoDraftExported`` is emitted after a
successful PDF generation. Both extend the kernel :class:`DomainEvent`
marker as frozen dataclasses — the only inheritance the architectural
tests allow for events.
"""

from __future__ import annotations

from dataclasses import dataclass

from naruszenia.kernel.shared_kernel.events import DomainEvent
from naruszenia.kernel.shared_kernel.types import IncidentId, Timestamp, UserId

__all__ = ["CsvRegisterExported", "UodoDraftExported"]


@dataclass(frozen=True)
class CsvRegisterExported(DomainEvent):
    """Emitted after the CSV stream has been fully produced.

    Carries the actor identity, the actor's IP, the final row count, and
    the generation timestamp. Published after the audit log entry is
    appended so a subscriber observing this event sees the same row count
    that the audit payload records.
    """

    actor_id: UserId
    actor_ip: str
    row_count: int
    generated_at: Timestamp


@dataclass(frozen=True)
class UodoDraftExported(DomainEvent):
    """Emitted after a successful per-incident PDF generation.

    Carries the internal incident id, the public id (used as the audit
    payload key), and the acting admin's identity. Published after the
    PDF bytes have been produced and the audit log has been appended.
    """

    incident_id: IncidentId
    public_id: str
    actor_id: UserId
    actor_ip: str
    generated_at: Timestamp
