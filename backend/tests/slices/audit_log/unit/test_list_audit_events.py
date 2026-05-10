from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from naruszenia.slices.audit_log.application.use_cases.list_audit_events import (
    make_list_audit_events,
)
from naruszenia.slices.audit_log.domain.exceptions import AuditFilterValidationError
from naruszenia.slices.audit_log.domain.projections import AuditEventView
from naruszenia.slices.audit_log.domain.value_objects import AuditFilter
from tests.slices.audit_log.conftest import FakeAuditEventReader


def _view(event_type: str = "INCIDENT_CREATED") -> AuditEventView:
    return AuditEventView(
        id=uuid4(),
        event_type=event_type,
        actor_id=None,
        actor_ip=None,
        incident_id=None,
        payload=None,
        occurred_at=datetime(2026, 5, 10, 12, 0, tzinfo=UTC),
    )


async def test_returns_events_and_total() -> None:
    reader = FakeAuditEventReader(rows=[_view(), _view(), _view("STATUS_CHANGED")])
    list_use_case = make_list_audit_events(reader=reader)

    events, total = await list_use_case(filter=AuditFilter(event_type="INCIDENT_CREATED"))

    assert len(events) == 2
    assert total == 2


async def test_date_from_greater_than_date_to_raises() -> None:
    reader = FakeAuditEventReader()
    list_use_case = make_list_audit_events(reader=reader)
    bad = AuditFilter(
        date_from=datetime(2026, 5, 10, tzinfo=UTC),
        date_to=datetime(2026, 5, 1, tzinfo=UTC),
    )

    with pytest.raises(AuditFilterValidationError):
        await list_use_case(filter=bad)


async def test_negative_limit_raises() -> None:
    reader = FakeAuditEventReader()
    list_use_case = make_list_audit_events(reader=reader)
    with pytest.raises(AuditFilterValidationError):
        await list_use_case(filter=AuditFilter(limit=-1))


async def test_empty_result_returns_zero_total() -> None:
    reader = FakeAuditEventReader()
    list_use_case = make_list_audit_events(reader=reader)
    events, total = await list_use_case(filter=AuditFilter())
    assert events == []
    assert total == 0
