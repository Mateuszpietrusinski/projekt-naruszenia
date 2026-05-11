"""Driven ports for the admin-review slice.

Each Protocol is the narrowest shape the slice requires of an outbound
dependency. The composition root binds concrete SQLAlchemy adapters here.
``AuditLog`` is the kernel Protocol re-used directly; ``AdminAuthDependency``
abstracts the FastAPI ``Depends(require_admin)`` call so use cases stay
framework-agnostic.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Protocol

from naruszenia.slices.admin_review.domain.entities import (
    AuditEventSummary,
    IncidentDetail,
    IncidentSummary,
)
from naruszenia.slices.admin_review.domain.value_objects import (
    AdminId,
    IncidentStatus,
    ListFilter,
    Pagination,
    RiskLevel,
)

__all__ = [
    "AdminAuthDependency",
    "AuditEventReader",
    "IncidentMutator",
    "IncidentReader",
]


class IncidentReader(Protocol):
    """Outbound port: read-only access to the ``incident`` table.

    Owned by admin-review. Does NOT import from ``incident_intake``; the
    composition root wires both slices to the same SQLAlchemy table via
    the shared kernel ``metadata``.
    """

    async def list(
        self,
        filter: ListFilter,
        pagination: Pagination,
    ) -> tuple[list[IncidentSummary], int]:
        """Return ``(summaries, total_count)`` matching the filter."""
        ...

    async def get_by_public_id(self, public_id: str) -> IncidentDetail | None:
        """Return full detail or ``None`` if no row with that ``public_id``."""
        ...


class IncidentMutator(Protocol):
    """Outbound port: write access to mutable incident fields.

    Each method executes inside the caller's database transaction. The caller
    is responsible for appending an audit event in the same transaction.
    """

    async def update_status(
        self,
        report_id: uuid.UUID,
        new_status: IncidentStatus,
    ) -> None:
        """Persist a status change."""
        ...

    async def update_risk_level(
        self,
        report_id: uuid.UUID,
        risk_level: RiskLevel,
    ) -> None:
        """Persist an admin ``risk_level`` override (PRD-012)."""
        ...

    async def update_supervisory_fields(
        self,
        report_id: uuid.UUID,
        supervisory_authority_notified: bool,
        supervisory_notification_date: date | None,
    ) -> None:
        """Persist supervisory-notification fields (PRD-033)."""
        ...

    async def apply_patch_with_version_check(
        self,
        report_id: uuid.UUID,
        expected_version: int,
        *,
        status: IncidentStatus | None,
        risk_level: RiskLevel | None,
        supervisory_authority_notified: bool | None,
        supervisory_notification_date: date | None,
    ) -> int:
        """Apply a combined PATCH conditional on ``version=expected_version``.

        Issues a single ``UPDATE incident SET ..., version = version + 1
        WHERE report_id = :id AND version = :expected`` and returns the
        affected rowcount (0 means the optimistic-concurrency check failed,
        per chore-quality-pass P1.4 / design §D3).

        Only the non-``None`` fields are written; the rest are left
        untouched. The caller is responsible for raising
        :class:`IncidentVersionConflict` when the return is 0.
        """
        ...


class AuditEventReader(Protocol):
    """Outbound port: read-only access to the ``audit_event`` table.

    Owned by admin-review. Fetches the timeline for one incident. Separate
    from the kernel :class:`AuditLog` *write* port.
    """

    async def list_for_incident(
        self,
        incident_id: uuid.UUID,
    ) -> list[AuditEventSummary]:
        """Return all audit events for the incident, sorted oldest-first."""
        ...


class AdminAuthDependency(Protocol):
    """Outbound port: verifies the admin access JWT.

    Wraps the kernel ``decode_access`` function. Returns an :class:`AdminId`
    on success; raises an HTTP exception (401) on failure. The slice never
    issues tokens — only consumes the result.
    """

    async def __call__(self) -> AdminId:
        """Verify the bearer token on the current request and return ``AdminId``."""
        ...
