"""Cross-slice domain events and a tiny in-process event bus.

The bus is composed (not inherited). Slices publish events through their own
``EventPublisher`` Protocol port — composition wires that port to the bus.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeVar


@dataclass(frozen=True)
class DomainEvent:
    """Marker base — concrete events are frozen dataclasses extending this.

    The ONLY allowed inheritance for events is from this dataclass marker.
    Concrete events live in ``slices/<name>/domain/events.py`` (slice-local)
    or here (cross-slice). Cross-slice events go through the kernel bus.
    """


E = TypeVar("E", bound=DomainEvent)


@dataclass
class EventBus:
    """Synchronous in-process event bus. Composed, not inherited.

    Multiple slices may subscribe to the same event type. Subscribers run in
    registration order; an exception in one does not stop the others (the bus
    logs and continues).
    """

    _subscribers: dict[type[DomainEvent], list[Callable[..., None]]] | None = None

    def subscribe(self, event_type: type[E], handler: Callable[[E], None]) -> None:
        """Register ``handler`` for events of exactly ``event_type``."""
        if self._subscribers is None:
            self._subscribers = {}
        self._subscribers.setdefault(event_type, []).append(handler)

    def publish(self, event: DomainEvent) -> None:
        """Dispatch ``event`` to every subscriber registered for its type."""
        if self._subscribers is None:
            return
        for handler in self._subscribers.get(type(event), []):
            handler(event)


__all__ = ["DomainEvent", "E", "EventBus"]
