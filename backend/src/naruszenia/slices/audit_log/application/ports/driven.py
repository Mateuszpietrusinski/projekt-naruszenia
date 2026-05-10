"""Driven (outbound) Protocols owned by the audit-log slice.

Each Protocol is narrow (Interface Segregation): only the methods the use
cases call. Concrete implementations live in ``adapters/driven/``.
"""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from naruszenia.slices.audit_log.domain.projections import AuditEventView
from naruszenia.slices.audit_log.domain.value_objects import (
    AuditFilter,
    DeletionLogEntry,
)

__all__ = [
    "AuditEventReader",
    "Clock",
    "DeletionLogWriter",
    "IpAnonymiser",
    "RetentionEnforcer",
]


class AuditEventReader(Protocol):
    """Driven port: read-only access to the ``audit_event`` table.

    Owned by this slice — not shared with the kernel ``AuditLog`` port,
    which is the write path. The two split is intentional: read concerns
    (filtering, pagination, projection shape) belong here.
    """

    async def list(self, filter: AuditFilter) -> list[AuditEventView]:
        """Return matching rows ordered by ``occurred_at DESC``."""
        ...

    async def count(self, filter: AuditFilter) -> int:
        """Return the total count of rows matching ``filter`` (no limit/offset)."""
        ...


class IpAnonymiser(Protocol):
    """Driven port: NULL the IP columns on rows older than a cutoff.

    Two separate operations because the two tables have different timestamp
    columns: ``audit_event.occurred_at`` vs ``incident.report_date``.
    PRD-035 mandates the NULL strategy (pure anonymisation).
    """

    async def anonymise_audit_events(self, older_than: datetime) -> int:
        """Set ``actor_ip = NULL`` for rows older than the cutoff. Return rowcount."""
        ...

    async def anonymise_incidents(self, older_than: datetime) -> int:
        """Set ``reporter_ip = NULL`` for incidents older than the cutoff. Return rowcount."""
        ...

    async def count_stale_audit_events(self, older_than: datetime) -> int:
        """Count audit_event rows older than ``older_than`` with non-null ``actor_ip``.

        Used by the dry-run path to report the would-be-anonymised count
        without mutating data.
        """
        ...

    async def count_stale_incidents(self, older_than: datetime) -> int:
        """Count incident rows older than ``older_than`` with non-null ``reporter_ip``."""
        ...


class RetentionEnforcer(Protocol):
    """Driven port: DELETE rows beyond the retention window.

    ``audit_event`` rows are deleted first so the FK ``ON DELETE SET NULL``
    relationship to ``incident`` does not require cascade logic when the
    incident rows are deleted second.
    """

    async def delete_old_audit_events(self, older_than: datetime) -> int:
        """DELETE ``audit_event`` rows where ``occurred_at < older_than``. Return rowcount."""
        ...

    async def delete_old_incidents(self, older_than: datetime) -> int:
        """DELETE ``incident`` rows where ``report_date < older_than``. Return rowcount."""
        ...

    async def count_old_audit_events(self, older_than: datetime) -> int:
        """Count would-be-deleted audit_event rows (dry-run support)."""
        ...

    async def count_old_incidents(self, older_than: datetime) -> int:
        """Count would-be-deleted incident rows (dry-run support)."""
        ...


class DeletionLogWriter(Protocol):
    """Driven port: append one row to ``archival_deletion_log``.

    The Protocol is intentionally write-only — no ``delete`` or ``update``
    method exists, mirroring the immutability of the underlying table.
    """

    async def record(self, entry: DeletionLogEntry) -> None:
        """Persist ``entry`` to ``archival_deletion_log``."""
        ...


class Clock(Protocol):
    """Driven port: source of the current UTC instant.

    Composition wires this to a concrete ``UtcClock``; tests substitute a
    fixed-time fake so retention/anonymisation logic is deterministic.
    """

    def now(self) -> datetime:
        """Return the current UTC datetime."""
        ...
