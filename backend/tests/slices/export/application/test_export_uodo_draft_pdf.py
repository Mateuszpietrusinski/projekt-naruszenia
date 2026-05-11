"""Application-layer tests for :func:`make_export_uodo_draft_pdf`."""

from __future__ import annotations

import pytest

from naruszenia.kernel.observability.audit_event import AuditEventType
from naruszenia.slices.export.application.use_cases.export_uodo_draft_pdf import (
    make_export_uodo_draft_pdf,
)
from naruszenia.slices.export.domain.exceptions import IncidentNotFound
from tests.slices.export.conftest import (
    FakeAuditLog,
    FakeIncidentReader,
    FakePdfRenderer,
    FrozenClock,
    make_admin_id,
    make_snapshot,
)

_CONTROLLER = "AHE Łódź"
_APP = "Naruszeń"


def _build_use_case(
    reader: FakeIncidentReader,
    renderer: FakePdfRenderer,
    audit: FakeAuditLog,
    clock: FrozenClock,
):
    return make_export_uodo_draft_pdf(
        incidents=reader,
        renderer=renderer,
        audit_log=audit,
        clock=clock,
        app_name=_APP,
        controller_name=_CONTROLLER,
    )


@pytest.mark.asyncio
async def test_happy_path_returns_pdf_bytes_and_writes_audit_event() -> None:
    snapshot = make_snapshot(public_id="AHE-2026-042")
    reader = FakeIncidentReader(snapshots={snapshot.public_id: snapshot})
    renderer = FakePdfRenderer(output=b"%PDF-1.4 deterministic-bytes")
    audit = FakeAuditLog()

    export = _build_use_case(reader, renderer, audit, FrozenClock())
    result = await export("AHE-2026-042", make_admin_id(), "10.0.0.1")

    assert result == b"%PDF-1.4 deterministic-bytes"
    assert len(audit.entries) == 1
    assert audit.entries[0].event_type == AuditEventType.EXPORT_PDF
    assert (audit.entries[0].payload or {})["incident_public_id"] == "AHE-2026-042"


@pytest.mark.asyncio
async def test_unknown_public_id_raises_incident_not_found() -> None:
    reader = FakeIncidentReader(snapshots={})
    renderer = FakePdfRenderer()
    audit = FakeAuditLog()
    export = _build_use_case(reader, renderer, audit, FrozenClock())

    with pytest.raises(IncidentNotFound):
        await export("AHE-2026-999", make_admin_id(), "10.0.0.1")

    # No audit event must be written on the unknown-id path.
    assert audit.entries == []
    # No render call must be made.
    assert renderer.received == []


@pytest.mark.asyncio
async def test_document_passed_to_renderer_has_five_sections() -> None:
    snapshot = make_snapshot(public_id="AHE-2026-042")
    reader = FakeIncidentReader(snapshots={snapshot.public_id: snapshot})
    renderer = FakePdfRenderer()
    audit = FakeAuditLog()
    clock = FrozenClock()
    export = _build_use_case(reader, renderer, audit, clock)

    await export("AHE-2026-042", make_admin_id(), "10.0.0.1")

    assert len(renderer.received) == 1
    document = renderer.received[0]
    sections = document.sections
    assert len(sections.dane_administratora) == 2
    assert len(sections.charakter_naruszenia) == 7
    assert len(sections.kategorie_danych) == 4
    assert len(sections.ocena_ryzyka) == 3
    assert len(sections.dzialania_naprawcze) == 4


@pytest.mark.asyncio
async def test_document_generated_at_uses_frozen_clock_value() -> None:
    snapshot = make_snapshot(public_id="AHE-2026-042")
    reader = FakeIncidentReader(snapshots={snapshot.public_id: snapshot})
    renderer = FakePdfRenderer()
    audit = FakeAuditLog()
    clock = FrozenClock()
    export = _build_use_case(reader, renderer, audit, clock)

    await export("AHE-2026-042", make_admin_id(), "10.0.0.1")

    document = renderer.received[0]
    assert document.generated_at == clock.fixed
    assert document.app_name == _APP
    assert document.controller_name == _CONTROLLER


@pytest.mark.asyncio
async def test_audit_payload_records_actor_id_and_ip() -> None:
    snapshot = make_snapshot(public_id="AHE-2026-042")
    reader = FakeIncidentReader(snapshots={snapshot.public_id: snapshot})
    renderer = FakePdfRenderer()
    audit = FakeAuditLog()
    actor = make_admin_id("22222222-2222-2222-2222-222222222222")
    export = _build_use_case(reader, renderer, audit, FrozenClock())

    await export("AHE-2026-042", actor, "192.0.2.99")

    entry = audit.entries[0]
    assert entry.actor_id == actor
    assert entry.actor_ip == "192.0.2.99"
