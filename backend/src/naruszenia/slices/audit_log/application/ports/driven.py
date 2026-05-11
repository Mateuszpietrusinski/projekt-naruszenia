"""Driven (outbound) Protocols owned by the audit-log slice.

Each Protocol is narrow (Interface Segregation): only the methods the use
cases call. Concrete implementations live in ``adapters/driven/``.
"""

from __future__ import annotations

from datetime import datetime
from typing import Protocol
from uuid import UUID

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
    """Driven port: NULL personal-data columns on stale incidents.

    chore-quality-pass P1.5 / design §D4: the retention pass MUST preserve
    the ``audit_event`` register (RODO Art. 33 ust. 5) and MUST only erase
    the personal-data columns on ``incident``. No row is ever deleted from
    either table by the retention pass.
    """

    async def find_old_incident_ids(self, older_than: datetime) -> list[UUID]:
        """Return the ``report_id`` of every incident older than the cutoff.

        Drives both the dry-run (no mutation) path and the apply path. Order
        is unspecified; callers are expected to write one audit event per
        returned id.
        """
        ...

    async def null_personal_data(self, incident_id: UUID) -> list[str]:
        """NULL all personal-data columns for the given incident.

        Returns the list of column names that were actually nulled (subset
        of the canonical list — implementations MAY omit columns whose
        value is already ``NULL``, or MAY return the full list verbatim;
        the contract is "what would auditors see in the diff").

        The implementation MUST NOT delete the incident row and MUST NOT
        delete any related ``audit_event`` rows.
        """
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
