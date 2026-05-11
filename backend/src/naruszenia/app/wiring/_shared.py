"""Shared collaborators used by multiple slice wiring modules.

The classes here exist because the wiring needs adapter shapes that aren't
present in any single slice (an :class:`EventPublisher` backed by the kernel
event bus; a UTC clock; the :class:`IncidentLookup` resolver used by
attachments). Each is a thin frozen-dataclass composition — no inheritance.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import cast

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.kernel.shared_kernel.events import DomainEvent, EventBus
from naruszenia.kernel.shared_kernel.types import IncidentId, Timestamp
from naruszenia.slices.incident_intake.adapters.driven.models import incident_table

__all__ = ["EventBusPublisher", "SessionIncidentLookup", "UtcClock"]


@dataclass(frozen=True)
class EventBusPublisher:
    """Tiny adapter that satisfies any slice's ``EventPublisher`` Protocol.

    Bridges the slice domain to the kernel :class:`EventBus`. The kernel bus
    handles subscriber dispatch; this adapter just forwards.
    """

    bus: EventBus

    def publish(self, event: DomainEvent) -> None:
        """Forward ``event`` to the kernel event bus."""
        self.bus.publish(event)


@dataclass(frozen=True)
class UtcClock:
    """Concrete clock returning the current UTC instant.

    Satisfies the ``Clock`` Protocol from every slice that declares one. Two
    methods because slices declare the port slightly differently (some take
    ``now()``, some take ``Timestamp``-typed); both return the same value.
    """

    def now(self) -> Timestamp:
        """Return the current UTC datetime, typed as :class:`Timestamp`."""
        return cast(Timestamp, datetime.now(tz=UTC))


@dataclass(frozen=True)
class SessionIncidentLookup:
    """``IncidentLookup`` adapter for the attachments slice.

    Resolves ``public_id`` to the internal :class:`IncidentId` (UUID) by
    querying the ``incident`` table. Lives in wiring (not in a slice) so the
    attachments slice does not import from incident_intake.
    """

    session: AsyncSession

    async def get_incident_id(self, public_id: str) -> IncidentId | None:
        """Look up the internal id for ``public_id``; return ``None`` if absent."""
        # incident PK column is ``report_id`` (not ``id``) — same canonical name used by
        # `attachment.incident_id FK -> incident.report_id` and `audit_event.incident_id`.
        stmt = select(incident_table.c.report_id).where(incident_table.c.public_id == public_id)
        result = await self.session.execute(stmt)
        row = result.first()
        if row is None:
            return None
        raw = row[0]
        if isinstance(raw, uuid.UUID):
            return cast(IncidentId, raw)
        return cast(IncidentId, uuid.UUID(str(raw)))
