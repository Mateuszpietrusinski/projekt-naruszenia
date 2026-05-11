"""Driven (outbound) Protocols for the export slice.

The use cases depend only on these Protocols. Concrete adapters live
either in ``adapters/driven/`` (this slice's own renderer) or in
``app/wiring/`` (composition-root site for the SQLAlchemy-backed
reader / lister). Tests substitute in-memory fakes that satisfy the
Protocols structurally.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Protocol

from naruszenia.kernel.observability.audit_event import AuditEntry
from naruszenia.kernel.shared_kernel.types import Timestamp
from naruszenia.slices.export.domain.value_objects import (
    IncidentSnapshot,
    UodoDraftDocument,
)

__all__ = [
    "AuditLog",
    "Clock",
    "IncidentLister",
    "IncidentReader",
    "PdfRenderer",
]


class IncidentReader(Protocol):
    """Resolve a ``public_id`` to a flat :class:`IncidentSnapshot`.

    Returns ``None`` when the public id matches no row — the use case
    maps that to :class:`IncidentNotFound`, which the HTTP layer maps to
    ``404`` (IDOR-safe: invalid ids do not leak existence information).
    """

    async def read(self, public_id: str) -> IncidentSnapshot | None:
        """Return the snapshot for ``public_id`` or ``None`` if absent."""
        ...


class IncidentLister(Protocol):
    """Yield every incident snapshot in submission order.

    The wiring adapter is expected to use SQLAlchemy ``stream_results=True``
    plus ``yield_per`` so the entire register never lives in memory
    simultaneously. The use case iterates lazily — there is no
    ``list_all() -> list[...]`` shape; only the streaming form.
    """

    def list_all(self) -> AsyncIterator[IncidentSnapshot]:
        """Return an async iterator over every stored incident."""
        ...


class PdfRenderer(Protocol):
    """Render a :class:`UodoDraftDocument` to PDF bytes.

    The implementation is expected to perform the (synchronous) PDF
    rendering off the event loop via :func:`asyncio.to_thread`. The use
    case awaits the result and treats it as opaque bytes.
    """

    async def render(self, document: UodoDraftDocument) -> bytes:
        """Return the rendered PDF bytes for ``document``."""
        ...


class AuditLog(Protocol):
    """Kernel-provided audit log; sourced from :mod:`kernel.shared_kernel`.

    The export slice declares its own Protocol shape (Interface
    Segregation) even though the kernel ships a concrete
    :class:`AuditLog` Protocol with the same signature — tests can swap
    in a fake without depending on the kernel module.
    """

    async def append(self, entry: AuditEntry) -> None:
        """Persist ``entry`` to the audit store."""
        ...


class Clock(Protocol):
    """UTC timestamp provider; injected so tests can freeze time."""

    def now(self) -> Timestamp:
        """Return the current UTC timestamp."""
        ...
