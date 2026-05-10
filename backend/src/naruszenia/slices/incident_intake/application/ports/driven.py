"""Driven (outbound) ports for incident_intake.

These Protocols describe what the use case needs from the outside world. The
composition root wires concrete adapters; tests substitute fakes.
"""

from __future__ import annotations

from typing import Protocol

from naruszenia.kernel.shared_kernel.events import DomainEvent
from naruszenia.kernel.shared_kernel.types import Timestamp
from naruszenia.slices.incident_intake.domain.entities import IncidentReport

__all__ = ["Clock", "EventPublisher", "IncidentRepository"]


class IncidentRepository(Protocol):
    """Outbound port for persisting and sequencing incident reports.

    Each slice owns its own narrow Protocol — do NOT reuse from another
    slice. The concrete adapter is :class:`SqlAlchemyIncidentRepository`
    (composed; not subclassing this Protocol).
    """

    async def save(self, report: IncidentReport) -> IncidentReport:
        """Persist a new report and return the saved entity unchanged."""
        ...

    async def next_sequence(self, year: int) -> int:
        """Return the next available sequence number for ``year`` (gap-free)."""
        ...


class EventPublisher(Protocol):
    """Narrow driven port for emitting domain events.

    Wired by ``composition.py`` to the kernel event bus. Synchronous
    publish — handlers are in-process; cross-process delivery is out of
    scope for this slice.
    """

    def publish(self, event: DomainEvent) -> None:
        """Dispatch ``event`` to all registered subscribers."""
        ...


class Clock(Protocol):
    """Driven port for the current time.

    Injected as a dependency so use-case unit tests can freeze time.
    """

    def now(self) -> Timestamp:
        """Return the current UTC timestamp."""
        ...
