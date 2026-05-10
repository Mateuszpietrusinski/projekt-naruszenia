"""``ShowIncident`` use case — full detail + audit timeline.

The reader returns a near-complete :class:`IncidentDetail`; this use case
attaches the timeline read separately so the SQLAlchemy reader does not need
to know about audit events.
"""

from __future__ import annotations

from dataclasses import replace

from naruszenia.slices.admin_review.application.ports.driven import (
    AuditEventReader,
    IncidentReader,
)
from naruszenia.slices.admin_review.application.ports.driving import ShowIncident
from naruszenia.slices.admin_review.domain.entities import IncidentDetail
from naruszenia.slices.admin_review.domain.exceptions import IncidentNotFound

__all__ = ["make_show_incident"]


def make_show_incident(
    reader: IncidentReader,
    audit_reader: AuditEventReader,
) -> ShowIncident:
    """Build the :class:`ShowIncident` callable.

    Raises :class:`IncidentNotFound` if the ``public_id`` does not match any
    row. The returned detail's ``audit_timeline`` and ``notes`` are populated
    from the audit reader; the incident reader returns these as empty lists.
    """

    async def show_incident(public_id: str) -> IncidentDetail:
        """Fetch full detail and merge the audit timeline."""
        detail = await reader.get_by_public_id(public_id)
        if detail is None:
            raise IncidentNotFound(public_id)
        timeline = await audit_reader.list_for_incident(detail.report_id)
        notes = [
            str(event.payload.get("note", ""))
            for event in timeline
            if event.event_type == "NOTE_ADDED"
        ]
        return replace(detail, audit_timeline=timeline, notes=notes)

    return show_incident
