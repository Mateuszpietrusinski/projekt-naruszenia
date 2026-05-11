"""Pure mapping from :class:`IncidentSnapshot` to one :class:`IncidentExportRow`.

PRD-014 fixes the column order — this module is the single source of truth
for that order and for the per-column formatting rules:

* ``reporter_email`` becomes the literal ``"[anonymous]"`` whenever the
  source row is anonymous (``report_type == "ANONYMOUS"``) or simply
  missing an email — both cases collapse to the same projection so the
  CSV consumer cannot tell them apart (privacy by default).
* ``breach_type`` is rendered as a semicolon-joined string when multi-valued.
* ``affected_persons_count`` becomes an empty string when ``None``.
* Booleans render as the lowercase ``"true"`` / ``"false"`` strings.
* Timestamps render as ISO-8601 UTC strings.

This is pure Python — the file imports neither ``csv`` nor any third-party
library. Serialization (the ``csv.writer`` call) is the application
layer's concern.
"""

from __future__ import annotations

from naruszenia.slices.export.domain.csv_safety import escape_csv_cell
from naruszenia.slices.export.domain.value_objects import (
    IncidentExportRow,
    IncidentSnapshot,
)

__all__ = ["CSV_COLUMNS", "HEADER_ROW", "row_from_snapshot"]


CSV_COLUMNS: tuple[str, ...] = (
    "public_id",
    "status",
    "report_type",
    "report_date",
    "incident_occurred_date",
    "reporter_email",
    "affected_persons_count",
    "breach_type",
    "risk_level",
    "supervisory_authority_notified",
)
"""Fixed column order for the PRD-014 CSV register dump."""


HEADER_ROW: str = ",".join(CSV_COLUMNS)
"""Header line written first to the CSV stream (no trailing newline)."""


_ANONYMOUS_REPORT_TYPE = "ANONYMOUS"
_ANONYMISED_EMAIL = "[anonymous]"


def _bool_to_csv(*, value: bool) -> str:
    """Render a Python ``bool`` as the lowercase CSV string ``true``/``false``."""
    return "true" if value else "false"


def _timestamp_to_csv(value: object) -> str:
    """Render a UTC ``Timestamp`` (or ``None``) as ISO-8601 / empty string.

    Accepts ``object`` because ``Timestamp`` is a ``NewType`` of
    ``datetime`` at runtime; using the actual ``datetime`` API keeps this
    helper independent of the kernel typing layer.
    """
    if value is None:
        return ""
    # datetime exposes isoformat() — duck-typing is intentional here.
    iso = value.isoformat()  # type: ignore[attr-defined]
    return str(iso)


def row_from_snapshot(snapshot: IncidentSnapshot) -> IncidentExportRow:
    """Project one :class:`IncidentSnapshot` to one :class:`IncidentExportRow`.

    Applies PRD-014 anonymisation and formatting rules. Pure function: same
    input always produces the same output; no I/O, no clock reads.

    Args:
        snapshot: The flat read-projection materialised by the wiring
            adapter.

    Returns:
        A frozen :class:`IncidentExportRow` ready to be written as one
        CSV line.
    """
    if snapshot.report_type == _ANONYMOUS_REPORT_TYPE or snapshot.reporter_email is None:
        reporter_email = _ANONYMISED_EMAIL
    else:
        reporter_email = snapshot.reporter_email

    affected_count = (
        "" if snapshot.affected_persons_count is None else str(snapshot.affected_persons_count)
    )
    breach_type_joined = ";".join(snapshot.breach_type)

    # chore-quality-pass P1.7 / design.md D8 — apply OWASP CSV-injection
    # escape uniformly to every cell handed to csv.writer downstream. The
    # apostrophe prefix is preserved verbatim through csv quoting so a
    # spreadsheet sees the value as text, never as a formula.
    return IncidentExportRow(
        public_id=escape_csv_cell(snapshot.public_id),
        status=escape_csv_cell(snapshot.status),
        report_type=escape_csv_cell(snapshot.report_type),
        report_date=escape_csv_cell(_timestamp_to_csv(snapshot.report_date)),
        incident_occurred_date=escape_csv_cell(_timestamp_to_csv(snapshot.incident_occurred_date)),
        reporter_email=escape_csv_cell(reporter_email),
        affected_persons_count=escape_csv_cell(affected_count),
        breach_type=escape_csv_cell(breach_type_joined),
        risk_level=escape_csv_cell(snapshot.risk_level),
        supervisory_authority_notified=escape_csv_cell(
            _bool_to_csv(value=snapshot.supervisory_authority_notified)
        ),
    )
