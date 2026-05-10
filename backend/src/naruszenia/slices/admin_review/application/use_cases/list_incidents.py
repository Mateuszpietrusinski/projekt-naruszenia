"""``ListIncidents`` use case — paginated filtered list of incident summaries.

No mutation, no audit write. The factory binds an :class:`IncidentReader`
and returns the inbound callable.
"""

from __future__ import annotations

from naruszenia.slices.admin_review.application.ports.driven import IncidentReader
from naruszenia.slices.admin_review.application.ports.driving import ListIncidents
from naruszenia.slices.admin_review.domain.entities import IncidentSummary
from naruszenia.slices.admin_review.domain.value_objects import ListFilter, Pagination

__all__ = ["make_list_incidents"]


def make_list_incidents(reader: IncidentReader) -> ListIncidents:
    """Build the :class:`ListIncidents` callable bound to ``reader``.

    Read-only operation; audit-logging the read itself is the composition
    root's decision (not mandated by this use case).
    """

    async def list_incidents(
        filter: ListFilter,
        pagination: Pagination,
    ) -> tuple[list[IncidentSummary], int]:
        """Return ``(items, total)`` for the given filter and pagination."""
        return await reader.list(filter, pagination)

    return list_incidents
