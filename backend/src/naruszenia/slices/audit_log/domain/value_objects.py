"""Value objects for audit-log filters, policies, and job results.

All are frozen dataclasses — composition over inheritance. None contain
behaviour beyond field storage; semantics live in use cases.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

__all__ = [
    "AnonymisationPolicy",
    "AuditFilter",
    "DeletionLogEntry",
    "JobResult",
    "RetentionPolicy",
]


@dataclass(frozen=True)
class AuditFilter:
    """Query parameters used by ``ListAuditEvents`` and ``ExportAuditEvents``.

    All fields are optional: ``None`` means "no filter". ``date_from`` and
    ``date_to`` are inclusive bounds on ``occurred_at``. ``limit`` and
    ``offset`` drive pagination; when both are ``None`` the caller receives
    every matching row (used by the CSV export path).
    """

    event_type: str | None = None
    incident_id: UUID | None = None
    actor_id: UUID | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    limit: int | None = 50
    offset: int | None = 0


@dataclass(frozen=True)
class RetentionPolicy:
    """Configuration for ``enforce_retention``.

    Rows whose timestamp (``occurred_at`` for ``audit_event`` and
    ``report_date`` for ``incident``) is older than ``max_age_days`` are
    candidates for deletion. Default 365 days satisfies PRD-025 (12-month
    retention; calendar-month-accurate retention is not required).
    """

    max_age_days: int = 365


@dataclass(frozen=True)
class AnonymisationPolicy:
    """Configuration for ``anonymise_old_ips``.

    Non-null IP addresses on rows older than ``grace_period_hours`` are set
    to ``NULL`` (PRD-035: pure anonymisation per RODO Art. 4(5)). Default
    72 hours mirrors the Art. 33 notification window.
    """

    grace_period_hours: int = 72


@dataclass(frozen=True)
class DeletionLogEntry:
    """One row destined for the ``archival_deletion_log`` table.

    Written by ``enforce_retention`` after a non-dry-run pass. ``deleted_from``
    names the logical target (e.g. ``"audit_event+incident"``). ``executed_by``
    is ``"system"`` for scheduler-driven runs.
    """

    deleted_count: int
    deleted_from: str
    deletion_date: datetime
    retention_period_days: int
    executed_by: str


@dataclass(frozen=True)
class JobResult:
    """Summary returned by ``anonymise_old_ips`` and ``enforce_retention``.

    ``affected_count`` is the row count that was (or would have been, in
    dry-run mode) mutated. ``dry_run`` faithfully echoes the parameter
    passed in so callers can assert what happened.
    """

    affected_count: int
    dry_run: bool
