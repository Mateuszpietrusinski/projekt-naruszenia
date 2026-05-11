"""Driving (inbound) Protocols for the export slice.

Two Protocols, one per user-facing capability:

* :class:`ExportRegisterCsv` streams CSV bytes; called by the HTTP layer
  and consumed by FastAPI's :class:`StreamingResponse`.
* :class:`ExportUodoDraftPdf` returns the PDF bytes for one incident.

The HTTP adapter calls these; tests substitute fakes.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Protocol

from naruszenia.kernel.shared_kernel.types import UserId

__all__ = ["ExportRegisterCsv", "ExportUodoDraftPdf"]


class ExportRegisterCsv(Protocol):
    """Driving port: stream CSV rows for every incident in the register.

    The returned :class:`AsyncIterator` yields the header line first,
    then one CSV row per stored incident. After the stream completes,
    the implementation appends one ``EXPORT_CSV`` audit entry — the
    audit write happens at the *end* of the iterator so a dropped
    connection does not produce a false-positive audit record.
    """

    def __call__(self, actor_id: UserId, actor_ip: str) -> AsyncIterator[bytes]:
        """Return an async iterator over CSV-encoded byte chunks."""
        ...


class ExportUodoDraftPdf(Protocol):
    """Driving port: render the UODO ZSI PDF draft for one incident.

    Returns the full PDF bytes (size is bounded by one incident's field
    count; a few KB at most). Raises :class:`IncidentNotFound` when the
    public id resolves to no row. On success, appends one ``EXPORT_PDF``
    audit entry before returning.
    """

    async def __call__(self, public_id: str, actor_id: UserId, actor_ip: str) -> bytes:
        """Return the rendered PDF bytes for ``public_id``."""
        ...
