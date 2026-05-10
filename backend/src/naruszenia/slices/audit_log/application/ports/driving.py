"""Driving (inbound) Protocols for the audit-log slice.

Callers — HTTP routers, scheduled jobs invoked by the composition root —
depend on these Protocols. The use-case factories return concrete callables
that satisfy them.
"""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from naruszenia.slices.audit_log.domain.projections import AuditEventView
from naruszenia.slices.audit_log.domain.value_objects import AuditFilter, JobResult

__all__ = [
    "AnonymiseOldIps",
    "EnforceRetention",
    "ExportAuditEvents",
    "ListAuditEvents",
]


class ListAuditEvents(Protocol):
    """Driving port: return a filtered, paginated list of audit events.

    Raises:
        AuditFilterValidationError: if the filter contains inconsistent
            parameters (e.g. ``date_from`` later than ``date_to``).
    """

    async def __call__(self, *, filter: AuditFilter) -> tuple[list[AuditEventView], int]:
        """Return ``(items, total)`` for the filter."""
        ...


class ExportAuditEvents(Protocol):
    """Driving port: serialise all matching audit events to CSV bytes.

    ``limit`` and ``offset`` on the filter are ignored — the export is always
    unbounded. The HTTP adapter sets ``Content-Disposition``.

    Raises:
        AuditFilterValidationError: on inconsistent filter parameters.
    """

    async def __call__(self, *, filter: AuditFilter) -> bytes:
        """Return CSV bytes for the filter."""
        ...


class AnonymiseOldIps(Protocol):
    """Driving port: scheduler-invokable IP anonymisation job.

    PRD-016 / PRD-035: rows older than the configured grace period have
    their IP columns set to ``NULL`` (pure anonymisation per RODO Art. 4(5)).
    """

    async def __call__(self, *, now: datetime, dry_run: bool = False) -> JobResult:
        """Run the anonymisation pass at the supplied reference time."""
        ...


class EnforceRetention(Protocol):
    """Driving port: scheduler-invokable retention job.

    PRD-025: deletes ``audit_event`` and ``incident`` rows older than the
    configured retention window, then writes one ``archival_deletion_log``
    row + one ``ARCHIVAL_DELETION`` audit event.
    """

    async def __call__(self, *, now: datetime, dry_run: bool = False) -> JobResult:
        """Run the retention pass at the supplied reference time."""
        ...
