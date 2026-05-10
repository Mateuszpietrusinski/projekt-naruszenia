"""``ShowAuditTimeline`` use case — read-only timeline for one incident."""

from __future__ import annotations

from naruszenia.slices.admin_review.application.ports.driven import (
    AuditEventReader,
    IncidentReader,
)
from naruszenia.slices.admin_review.application.ports.driving import ShowAuditTimeline
from naruszenia.slices.admin_review.domain.entities import AuditEventSummary
from naruszenia.slices.admin_review.domain.exceptions import IncidentNotFound

__all__ = ["make_show_audit"]


def make_show_audit(
    reader: IncidentReader,
    audit_reader: AuditEventReader,
) -> ShowAuditTimeline:
    """Build the :class:`ShowAuditTimeline` callable.

    Verifies the incident exists (raises :class:`IncidentNotFound` if not),
    then delegates to ``audit_reader.list_for_incident``. The audit reader
    guarantees oldest-first ordering.
    """

    async def show_audit(public_id: str) -> list[AuditEventSummary]:
        """Fetch the timeline; raise ``IncidentNotFound`` for missing incidents."""
        existing = await reader.get_by_public_id(public_id)
        if existing is None:
            raise IncidentNotFound(public_id)
        return await audit_reader.list_for_incident(existing.report_id)

    return show_audit
