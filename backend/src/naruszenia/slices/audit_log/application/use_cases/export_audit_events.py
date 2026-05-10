"""Use case: ``ExportAuditEvents``.

Serialises the filtered audit-event list to CSV bytes. Uses the stdlib
``csv`` module for correctness (quoting, escaping) — no string-templating.
"""

from __future__ import annotations

import csv
import io
import json
from dataclasses import replace

from naruszenia.slices.audit_log.application.ports.driven import AuditEventReader
from naruszenia.slices.audit_log.application.ports.driving import ExportAuditEvents
from naruszenia.slices.audit_log.application.use_cases.list_audit_events import (
    _validate_filter,
)
from naruszenia.slices.audit_log.domain.value_objects import AuditFilter

__all__ = ["CSV_HEADER", "make_export_audit_events"]


CSV_HEADER: tuple[str, ...] = (
    "id",
    "event_type",
    "actor_id",
    "actor_ip",
    "incident_id",
    "occurred_at",
    "payload",
)
"""Ordered column header for the CSV export."""


def make_export_audit_events(*, reader: AuditEventReader) -> ExportAuditEvents:
    """Build the ``ExportAuditEvents`` callable from an ``AuditEventReader``.

    Pagination is intentionally stripped from the filter: the export is
    always unbounded. ``payload`` is serialised as JSON inside the CSV
    column so the cell contains a single string the spreadsheet can parse.
    """

    async def _run(*, filter: AuditFilter) -> bytes:
        """Validate, fetch all matching rows, write CSV."""
        _validate_filter(filter)
        unbounded = replace(filter, limit=None, offset=None)
        rows = await reader.list(unbounded)

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(CSV_HEADER)
        for view in rows:
            writer.writerow(
                (
                    str(view.id),
                    view.event_type,
                    "" if view.actor_id is None else str(view.actor_id),
                    "" if view.actor_ip is None else view.actor_ip,
                    "" if view.incident_id is None else str(view.incident_id),
                    view.occurred_at.isoformat(),
                    "" if view.payload is None else json.dumps(view.payload, sort_keys=True),
                ),
            )
        return buf.getvalue().encode("utf-8")

    return _run
