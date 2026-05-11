"""Application-layer tests for :func:`make_export_register_csv`."""

from __future__ import annotations

import pytest

from naruszenia.kernel.observability.audit_event import AuditEventType
from naruszenia.slices.export.application.use_cases.export_register_csv import (
    make_export_register_csv,
)
from tests.slices.export.conftest import (
    FakeAuditLog,
    FakeIncidentLister,
    FrozenClock,
    make_admin_id,
    make_snapshot,
)


async def _drain(gen: object) -> list[bytes]:
    """Collect every byte chunk from an async iterator into a list."""
    chunks: list[bytes] = []
    async for chunk in gen:  # type: ignore[attr-defined]
        chunks.append(chunk)
    return chunks


@pytest.mark.asyncio
async def test_empty_register_yields_only_header_and_audits_zero_rows() -> None:
    audit = FakeAuditLog()
    lister = FakeIncidentLister(snapshots=[])
    export = make_export_register_csv(incidents=lister, audit_log=audit, clock=FrozenClock())

    chunks = await _drain(export(make_admin_id(), "10.0.0.1"))

    assert len(chunks) == 1
    assert chunks[0].decode("utf-8").strip().startswith("public_id,")
    assert len(audit.entries) == 1
    assert audit.entries[0].event_type == AuditEventType.EXPORT_CSV
    assert (audit.entries[0].payload or {})["row_count"] == 0


@pytest.mark.asyncio
async def test_three_row_register_yields_header_plus_three_data_lines() -> None:
    audit = FakeAuditLog()
    lister = FakeIncidentLister(
        snapshots=[
            make_snapshot(public_id="AHE-2026-001"),
            make_snapshot(public_id="AHE-2026-002"),
            make_snapshot(public_id="AHE-2026-003"),
        ]
    )
    export = make_export_register_csv(incidents=lister, audit_log=audit, clock=FrozenClock())

    chunks = await _drain(export(make_admin_id(), "10.0.0.1"))

    # 1 header chunk + 3 row chunks
    assert len(chunks) == 4
    body = b"".join(chunks).decode("utf-8")
    assert body.count("\n") == 4  # header + 3 rows, each newline-terminated
    assert "AHE-2026-001" in body
    assert "AHE-2026-002" in body
    assert "AHE-2026-003" in body
    assert (audit.entries[0].payload or {})["row_count"] == 3


@pytest.mark.asyncio
async def test_anonymous_row_masks_reporter_email() -> None:
    audit = FakeAuditLog()
    lister = FakeIncidentLister(
        snapshots=[
            make_snapshot(
                public_id="AHE-2026-009",
                report_type="ANONYMOUS",
                reporter_email=None,
            )
        ]
    )
    export = make_export_register_csv(incidents=lister, audit_log=audit, clock=FrozenClock())

    chunks = await _drain(export(make_admin_id(), "10.0.0.1"))

    body = b"".join(chunks).decode("utf-8")
    assert "[anonymous]" in body
    assert "@" not in body.split("\n")[1]  # second line is the row; no email leak


@pytest.mark.asyncio
async def test_audit_event_records_actor_id_and_ip() -> None:
    audit = FakeAuditLog()
    lister = FakeIncidentLister(snapshots=[make_snapshot()])
    export = make_export_register_csv(incidents=lister, audit_log=audit, clock=FrozenClock())

    actor = make_admin_id("22222222-2222-2222-2222-222222222222")
    await _drain(export(actor, "192.0.2.42"))

    entry = audit.entries[0]
    assert entry.actor_id == actor
    assert entry.actor_ip == "192.0.2.42"


@pytest.mark.asyncio
async def test_audit_event_uses_clock_for_generated_at() -> None:
    audit = FakeAuditLog()
    lister = FakeIncidentLister(snapshots=[make_snapshot()])
    clock = FrozenClock()
    export = make_export_register_csv(incidents=lister, audit_log=audit, clock=clock)

    await _drain(export(make_admin_id(), "10.0.0.1"))

    payload = audit.entries[0].payload or {}
    assert payload["generated_at"] == clock.fixed.isoformat()


@pytest.mark.asyncio
async def test_multi_value_breach_type_is_semicolon_joined_in_csv() -> None:
    audit = FakeAuditLog()
    lister = FakeIncidentLister(
        snapshots=[
            make_snapshot(
                public_id="AHE-2026-077",
                breach_type=("CONFIDENTIALITY", "INTEGRITY"),
            )
        ]
    )
    export = make_export_register_csv(incidents=lister, audit_log=audit, clock=FrozenClock())

    chunks = await _drain(export(make_admin_id(), "10.0.0.1"))
    body = b"".join(chunks).decode("utf-8")

    assert "CONFIDENTIALITY;INTEGRITY" in body
