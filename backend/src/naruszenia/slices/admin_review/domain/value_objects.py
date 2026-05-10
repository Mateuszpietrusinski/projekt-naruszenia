"""Value objects for the admin-review slice.

Defines closed-set enums (``IncidentStatus``, ``RiskLevel``), an ``AdminId``
wrapper for the authenticated admin's UUID, and the two query value objects
(``Pagination``, ``ListFilter``) consumed by the ``ListIncidents`` use case.
All dataclasses are frozen and validate their invariants in ``__post_init__``.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

__all__ = [
    "AdminId",
    "IncidentStatus",
    "ListFilter",
    "Pagination",
    "RiskLevel",
]


_LIMIT_MAX = 100
_LIMIT_MIN = 1


class IncidentStatus(StrEnum):
    """Closed set of lifecycle states for an incident row.

    Maps 1:1 to the ``status`` column on the ``incident`` table. Transitions
    are validated in the ``update_incident`` use case (currently any-to-any
    is permitted; future change can tighten).
    """

    SUBMITTED = "SUBMITTED"
    IN_REVIEW = "IN_REVIEW"
    PENDING_INFO = "PENDING_INFO"
    ESCALATED_UODO = "ESCALATED_UODO"
    CLOSED_NO_BREACH = "CLOSED_NO_BREACH"
    CLOSED_RESOLVED = "CLOSED_RESOLVED"
    ARCHIVED = "ARCHIVED"


class RiskLevel(StrEnum):
    """ENISA risk classification stored per incident.

    Matches the ``risk_level`` column populated by ``incident_intake`` and
    optionally overridden by the admin via PATCH (covers PRD-012).
    """

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    VERY_HIGH = "VERY_HIGH"


@dataclass(frozen=True)
class AdminId:
    """Identifies the authenticated admin performing an action.

    Wraps the UUID extracted from the access JWT ``sub`` claim by the
    ``require_admin`` HTTP dependency. Passed unchanged into every use case
    that mutates data so the audit-event ``actor_id`` is set correctly.
    """

    value: uuid.UUID

    def __str__(self) -> str:
        """Return the UUID as a canonical string."""
        return str(self.value)


@dataclass(frozen=True)
class Pagination:
    """Offset-based pagination parameters.

    The driving HTTP adapter clamps ``limit`` to ``[1, 100]`` and ``offset``
    to non-negative before construction; this dataclass re-asserts those
    bounds so the use case never sees an invalid range.
    """

    limit: int
    offset: int

    def __post_init__(self) -> None:
        """Validate bounds after frozen construction."""
        if self.limit < _LIMIT_MIN or self.limit > _LIMIT_MAX:
            raise ValueError(
                f"limit must be {_LIMIT_MIN}..{_LIMIT_MAX}, got {self.limit}"
            )
        if self.offset < 0:
            raise ValueError(f"offset must be >= 0, got {self.offset}")


@dataclass(frozen=True)
class ListFilter:
    """Declarative filter applied to the incident list query.

    All fields are optional — a filter with every field ``None`` returns the
    full table (paginated). ``reporter_email`` is a case-insensitive partial
    match (SQL ``ILIKE %value%``). ``date_from`` / ``date_to`` are inclusive
    bounds on ``incident.report_date``. ``sort_by`` accepts ``"report_date"``
    (default) or ``"status"``; ``sort_dir`` accepts ``"asc"`` or ``"desc"``.
    """

    status: IncidentStatus | None = None
    risk_level: RiskLevel | None = None
    date_from: date | None = None
    date_to: date | None = None
    reporter_email: str | None = None
    sort_by: str = "report_date"
    sort_dir: str = "desc"
