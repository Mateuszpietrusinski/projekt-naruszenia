from __future__ import annotations

import uuid
from datetime import UTC, date, datetime

import pytest

from naruszenia.kernel.observability.audit_event import AuditEventType
from naruszenia.slices.admin_review.application.use_cases.list_incidents import (
    make_list_incidents,
)
from naruszenia.slices.admin_review.application.use_cases.show_audit import (
    make_show_audit,
)
from naruszenia.slices.admin_review.application.use_cases.show_incident import (
    make_show_incident,
)
from naruszenia.slices.admin_review.application.use_cases.update_incident import (
    make_update_incident,
)
from naruszenia.slices.admin_review.domain.entities import AdminNote
from naruszenia.slices.admin_review.domain.exceptions import (
    IncidentNotFound,
    NoteTextTooLong,
    SupervisoryDateInFuture,
    SupervisoryDateRequired,
)
from naruszenia.slices.admin_review.domain.value_objects import (
    AdminId,
    IncidentStatus,
    ListFilter,
    Pagination,
    RiskLevel,
)
from tests.slices.admin_review.conftest import (
    FakeAuditEventReader,
    FakeAuditLog,
    FakeIncidentMutator,
    FakeIncidentReader,
    make_detail,
    make_summary_entry,
)


@pytest.mark.asyncio
async def test_list_incidents_delegates_filter_and_pagination() -> None:
    reader = FakeIncidentReader()
    d1 = make_detail("AHE-2026-001")
    d2 = make_detail("AHE-2026-002")
    reader.by_public_id = {"AHE-2026-001": d1, "AHE-2026-002": d2}
    use_case = make_list_incidents(reader)

    items, total = await use_case(
        filter=ListFilter(status=IncidentStatus.SUBMITTED),
        pagination=Pagination(limit=20, offset=0),
    )

    assert total == 2
    assert len(items) == 2
    assert reader.list_filters[-1][0].status is IncidentStatus.SUBMITTED


@pytest.mark.asyncio
async def test_show_incident_raises_when_missing() -> None:
    reader = FakeIncidentReader()
    audit = FakeAuditEventReader()
    use_case = make_show_incident(reader, audit)
    with pytest.raises(IncidentNotFound):
        await use_case("AHE-2026-999")


@pytest.mark.asyncio
async def test_show_incident_merges_timeline_and_notes() -> None:
    detail = make_detail("AHE-2026-010")
    reader = FakeIncidentReader(by_public_id={"AHE-2026-010": detail})
    audit = FakeAuditEventReader(
        by_incident={
            detail.report_id: [
                make_summary_entry(detail.report_id, "INCIDENT_CREATED"),
                make_summary_entry(
                    detail.report_id, "NOTE_ADDED", payload={"note": "Looks bad"}
                ),
            ]
        }
    )
    use_case = make_show_incident(reader, audit)
    result = await use_case("AHE-2026-010")
    assert len(result.audit_timeline) == 2
    assert result.notes == ["Looks bad"]


@pytest.mark.asyncio
async def test_show_audit_raises_when_missing() -> None:
    reader = FakeIncidentReader()
    audit = FakeAuditEventReader()
    use_case = make_show_audit(reader, audit)
    with pytest.raises(IncidentNotFound):
        await use_case("AHE-2026-404")


@pytest.mark.asyncio
async def test_update_incident_validates_note_length() -> None:
    detail = make_detail("AHE-2026-011")
    reader = FakeIncidentReader(by_public_id={"AHE-2026-011": detail})
    mutator = FakeIncidentMutator()
    audit_reader = FakeAuditEventReader()
    audit_log = FakeAuditLog()
    use_case = make_update_incident(reader, mutator, audit_reader, audit_log)

    with pytest.raises(NoteTextTooLong):
        await use_case(
            public_id="AHE-2026-011",
            note=AdminNote(text="x" * 2001),
            actor=AdminId(value=uuid.uuid4()),
            actor_ip=None,
        )

    assert mutator.status_updates == []
    assert audit_log.appended == []


@pytest.mark.asyncio
async def test_update_incident_requires_supervisory_date() -> None:
    detail = make_detail("AHE-2026-033")
    reader = FakeIncidentReader(by_public_id={"AHE-2026-033": detail})
    mutator = FakeIncidentMutator()
    audit_reader = FakeAuditEventReader()
    audit_log = FakeAuditLog()
    use_case = make_update_incident(reader, mutator, audit_reader, audit_log)

    with pytest.raises(SupervisoryDateRequired):
        await use_case(
            public_id="AHE-2026-033",
            note=AdminNote(supervisory_authority_notified=True),
            actor=AdminId(value=uuid.uuid4()),
            actor_ip=None,
        )


@pytest.mark.asyncio
async def test_update_incident_rejects_future_supervisory_date() -> None:
    detail = make_detail("AHE-2026-033")
    reader = FakeIncidentReader(by_public_id={"AHE-2026-033": detail})
    mutator = FakeIncidentMutator()
    audit_reader = FakeAuditEventReader()
    audit_log = FakeAuditLog()
    today = datetime(2026, 5, 10, 12, 0, tzinfo=UTC)
    tomorrow = date(2026, 5, 11)
    use_case = make_update_incident(
        reader, mutator, audit_reader, audit_log, clock=lambda: today
    )

    with pytest.raises(SupervisoryDateInFuture):
        await use_case(
            public_id="AHE-2026-033",
            note=AdminNote(
                supervisory_authority_notified=True,
                supervisory_notification_date=tomorrow,
            ),
            actor=AdminId(value=uuid.uuid4()),
            actor_ip=None,
        )


@pytest.mark.asyncio
async def test_update_incident_raises_not_found() -> None:
    reader = FakeIncidentReader()
    mutator = FakeIncidentMutator()
    audit_reader = FakeAuditEventReader()
    audit_log = FakeAuditLog()
    use_case = make_update_incident(reader, mutator, audit_reader, audit_log)
    with pytest.raises(IncidentNotFound):
        await use_case(
            public_id="AHE-2026-XXX",
            note=AdminNote(status=IncidentStatus.IN_REVIEW),
            actor=AdminId(value=uuid.uuid4()),
            actor_ip=None,
        )


@pytest.mark.asyncio
async def test_update_incident_writes_one_audit_event_for_status_change() -> None:
    detail = make_detail("AHE-2026-010", status=IncidentStatus.SUBMITTED)
    reader = FakeIncidentReader(by_public_id={"AHE-2026-010": detail})
    mutator = FakeIncidentMutator(backing={"AHE-2026-010": detail})
    # Mirror mutator changes back into the reader so the refresh sees the new state.
    reader.by_public_id = mutator.backing
    audit_reader = FakeAuditEventReader()
    audit_log = FakeAuditLog()
    use_case = make_update_incident(reader, mutator, audit_reader, audit_log)

    refreshed = await use_case(
        public_id="AHE-2026-010",
        note=AdminNote(status=IncidentStatus.IN_REVIEW),
        actor=AdminId(value=uuid.uuid4()),
        actor_ip="127.0.0.1",
    )

    assert refreshed.status is IncidentStatus.IN_REVIEW
    assert len(audit_log.appended) == 1
    entry = audit_log.appended[0]
    assert entry.event_type is AuditEventType.STATUS_CHANGED
    assert entry.payload == {"old_status": "SUBMITTED", "new_status": "IN_REVIEW"}


@pytest.mark.asyncio
async def test_update_incident_writes_note_added_when_only_text_present() -> None:
    detail = make_detail("AHE-2026-011")
    reader = FakeIncidentReader(by_public_id={"AHE-2026-011": detail})
    mutator = FakeIncidentMutator(backing={"AHE-2026-011": detail})
    reader.by_public_id = mutator.backing
    audit_reader = FakeAuditEventReader()
    audit_log = FakeAuditLog()
    use_case = make_update_incident(reader, mutator, audit_reader, audit_log)

    await use_case(
        public_id="AHE-2026-011",
        note=AdminNote(text="Confirmed."),
        actor=AdminId(value=uuid.uuid4()),
        actor_ip="127.0.0.1",
    )

    assert len(audit_log.appended) == 1
    assert audit_log.appended[0].event_type is AuditEventType.NOTE_ADDED
    assert (audit_log.appended[0].payload or {}).get("note") == "Confirmed."


@pytest.mark.asyncio
async def test_update_incident_supervisory_today_accepted() -> None:
    detail = make_detail("AHE-2026-033")
    reader = FakeIncidentReader(by_public_id={"AHE-2026-033": detail})
    mutator = FakeIncidentMutator(backing={"AHE-2026-033": detail})
    reader.by_public_id = mutator.backing
    audit_reader = FakeAuditEventReader()
    audit_log = FakeAuditLog()
    today = datetime(2026, 5, 10, 12, 0, tzinfo=UTC)
    use_case = make_update_incident(
        reader, mutator, audit_reader, audit_log, clock=lambda: today
    )

    refreshed = await use_case(
        public_id="AHE-2026-033",
        note=AdminNote(
            supervisory_authority_notified=True,
            supervisory_notification_date=today.date(),
        ),
        actor=AdminId(value=uuid.uuid4()),
        actor_ip=None,
    )

    assert refreshed.supervisory_authority_notified is True
    assert refreshed.supervisory_notification_date == today.date()
    assert len(audit_log.appended) == 1


@pytest.mark.asyncio
async def test_update_incident_risk_override_records_event() -> None:
    detail = make_detail("AHE-2026-012", risk_level=RiskLevel.LOW)
    reader = FakeIncidentReader(by_public_id={"AHE-2026-012": detail})
    mutator = FakeIncidentMutator(backing={"AHE-2026-012": detail})
    reader.by_public_id = mutator.backing
    audit_reader = FakeAuditEventReader()
    audit_log = FakeAuditLog()
    use_case = make_update_incident(reader, mutator, audit_reader, audit_log)

    refreshed = await use_case(
        public_id="AHE-2026-012",
        note=AdminNote(risk_level=RiskLevel.HIGH),
        actor=AdminId(value=uuid.uuid4()),
        actor_ip=None,
    )

    assert refreshed.risk_level is RiskLevel.HIGH
    assert audit_log.appended[0].event_type is AuditEventType.INCIDENT_UPDATED
    assert (audit_log.appended[0].payload or {}).get("new_risk_level") == "HIGH"
