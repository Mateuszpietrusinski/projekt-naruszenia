from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from naruszenia.slices.audit_log.application.use_cases.export_audit_events import (
    CSV_HEADER,
    make_export_audit_events,
)
from naruszenia.slices.audit_log.domain.projections import AuditEventView
from naruszenia.slices.audit_log.domain.value_objects import AuditFilter
from tests.slices.audit_log.conftest import FakeAuditEventReader


def _view(et: str = "INCIDENT_CREATED") -> AuditEventView:
    return AuditEventView(
        id=uuid4(),
        event_type=et,
        actor_id=uuid4(),
        actor_ip="203.0.113.1",
        incident_id=uuid4(),
        payload={"k": "v"},
        occurred_at=datetime(2026, 5, 1, 12, 0, tzinfo=UTC),
    )


async def test_csv_header_first_row() -> None:
    reader = FakeAuditEventReader(rows=[_view(), _view()])
    export = make_export_audit_events(reader=reader)

    body = await export(filter=AuditFilter())
    first_line = body.decode("utf-8").splitlines()[0]
    assert first_line.split(",") == list(CSV_HEADER)


async def test_csv_row_count_matches_reader() -> None:
    reader = FakeAuditEventReader(rows=[_view(), _view(), _view()])
    export = make_export_audit_events(reader=reader)

    body = await export(filter=AuditFilter())
    # header + 3 data rows
    assert len(body.decode("utf-8").splitlines()) == 4


async def test_export_strips_pagination_from_filter() -> None:
    """Export is unbounded — limit/offset must be ignored."""
    reader = FakeAuditEventReader(rows=[_view() for _ in range(5)])
    export = make_export_audit_events(reader=reader)

    body = await export(filter=AuditFilter(limit=2, offset=1))
    # all 5 rows + header
    assert len(body.decode("utf-8").splitlines()) == 6
