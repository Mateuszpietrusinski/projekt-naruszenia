"""``ExportRegisterCsv`` use-case factory.

The factory closes over the driven collaborators and returns an
async-generator callable that the HTTP layer attaches to a
``StreamingResponse``. The audit log entry is appended at the **end**
of the generator's loop — a client that drops the connection mid-stream
will not produce a false-positive audit record.

``csv`` is a stdlib module so importing it from the application layer
does not violate the hexagonal boundary (the architectural tests gate
on third-party I/O libraries, not on stdlib serialisation helpers).
"""

from __future__ import annotations

import csv
import io
from collections.abc import AsyncIterator

from naruszenia.kernel.observability.audit_event import AuditEntry, AuditEventType
from naruszenia.kernel.shared_kernel.types import UserId
from naruszenia.slices.export.application.ports.driven import (
    AuditLog,
    Clock,
    IncidentLister,
)
from naruszenia.slices.export.application.ports.driving import ExportRegisterCsv
from naruszenia.slices.export.domain.csv_projection import (
    HEADER_ROW,
    row_from_snapshot,
)
from naruszenia.slices.export.domain.value_objects import IncidentExportRow

__all__ = ["make_export_register_csv"]


def _row_to_csv_line(row: IncidentExportRow) -> bytes:
    """Serialise one :class:`IncidentExportRow` to a CSV byte line.

    Uses ``csv.writer`` over a fresh :class:`io.StringIO` per row so the
    standard library handles quoting / escaping correctly. The yielded
    bytes include the trailing newline written by ``csv.writer``.
    """
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        (
            row.public_id,
            row.status,
            row.report_type,
            row.report_date,
            row.incident_occurred_date,
            row.reporter_email,
            row.affected_persons_count,
            row.breach_type,
            row.risk_level,
            row.supervisory_authority_notified,
        )
    )
    return buffer.getvalue().encode("utf-8")


def make_export_register_csv(
    *,
    incidents: IncidentLister,
    audit_log: AuditLog,
    clock: Clock,
) -> ExportRegisterCsv:
    """Build the :class:`ExportRegisterCsv` driving callable.

    All collaborators are passed in by the composition root. The factory
    closes over them and returns a function that, when called, returns an
    async generator. The generator yields the header row, then one row
    per snapshot, and finally appends one ``EXPORT_CSV`` audit entry.

    Args:
        incidents: Driven port streaming :class:`IncidentSnapshot` rows.
        audit_log: Kernel audit-log port.
        clock: Driven clock returning UTC ``Timestamp`` values.

    Returns:
        A callable conforming to :class:`ExportRegisterCsv`.
    """

    def export(actor_id: UserId, actor_ip: str) -> AsyncIterator[bytes]:
        """Return an async iterator over CSV bytes; audit-on-completion."""

        async def _generator() -> AsyncIterator[bytes]:
            """Yield header, then per-row CSV bytes, then audit on completion."""
            yield (HEADER_ROW + "\n").encode("utf-8")
            row_count = 0
            async for snapshot in incidents.list_all():
                row = row_from_snapshot(snapshot)
                yield _row_to_csv_line(row)
                row_count += 1
            await audit_log.append(
                AuditEntry(
                    event_type=AuditEventType.EXPORT_CSV,
                    incident_id=None,
                    actor_id=actor_id,
                    actor_ip=actor_ip,
                    payload={
                        "row_count": row_count,
                        "generated_at": clock.now().isoformat(),
                    },
                )
            )

        return _generator()

    return export
