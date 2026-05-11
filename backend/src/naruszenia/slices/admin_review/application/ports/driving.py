"""Driving ports for the admin-review slice.

Each Protocol declares the inbound shape callable by the driving HTTP adapter.
Use-case factories return objects structurally satisfying these Protocols.
"""

from __future__ import annotations

from typing import Protocol

from naruszenia.slices.admin_review.domain.entities import (
    AuditEventSummary,
    IncidentDetail,
    IncidentSummary,
)
from naruszenia.slices.admin_review.domain.value_objects import (
    AdminId,
    ListFilter,
    Pagination,
)

__all__ = [
    "ListIncidents",
    "ShowAuditTimeline",
    "ShowIncident",
    "UpdateIncident",
]


class ListIncidents(Protocol):
    """Inbound port: returns a filtered, paginated list of incident summaries."""

    async def __call__(
        self,
        filter: ListFilter,
        pagination: Pagination,
    ) -> tuple[list[IncidentSummary], int]:
        """Return ``(items, total_count)`` for the given filter and pagination."""
        ...


class ShowIncident(Protocol):
    """Inbound port: returns the full detail of a single incident."""

    async def __call__(self, public_id: str) -> IncidentDetail:
        """Fetch a complete incident or raise ``IncidentNotFound``."""
        ...


class UpdateIncident(Protocol):
    """Inbound port: applies a PATCH mutation to an incident.

    Validates the payload, calls the appropriate mutator method, appends one
    audit event in the same transaction, and returns the refreshed detail.
    """

    async def __call__(
        self,
        public_id: str,
        note: object,
        actor: AdminId,
        actor_ip: str | None,
        expected_version: int | None = None,
    ) -> IncidentDetail:
        """Mutate the incident and return the updated detail view.

        ``note`` is an :class:`AdminNote` value; typed as ``object`` here to
        avoid a circular import with ``domain.entities``. ``expected_version``
        is parsed from the request's ``If-Match`` header by the HTTP adapter
        (chore-quality-pass P1.4); when present and the row's current version
        differs, :class:`IncidentVersionConflict` is raised. ``None`` means
        the caller did not send an ``If-Match`` (deprecation window).
        """
        ...


class ShowAuditTimeline(Protocol):
    """Inbound port: returns the ordered audit timeline for one incident."""

    async def __call__(self, public_id: str) -> list[AuditEventSummary]:
        """Fetch all audit events for the incident, sorted oldest-first."""
        ...
