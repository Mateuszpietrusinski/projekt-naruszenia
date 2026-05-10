from __future__ import annotations

from datetime import UTC, datetime, timedelta

from naruszenia.slices.audit_log.application.use_cases.anonymise_old_ips import (
    make_anonymise_old_ips,
)
from naruszenia.slices.audit_log.domain.value_objects import AnonymisationPolicy
from tests.slices.audit_log.conftest import FakeAuditLog, FakeIpAnonymiser

NOW = datetime(2026, 5, 10, 12, 0, tzinfo=UTC)


async def test_dry_run_does_not_mutate_or_audit() -> None:
    anonymiser = FakeIpAnonymiser(audit_stale_count=4, incident_stale_count=2)
    audit_log = FakeAuditLog()
    job = make_anonymise_old_ips(
        anonymiser=anonymiser, audit_log=audit_log, policy=AnonymisationPolicy()
    )

    result = await job(now=NOW, dry_run=True)

    assert result.dry_run is True
    assert result.affected_count == 6
    # No mutation methods were called
    assert anonymiser.audit_to_anonymise == 0
    assert anonymiser.incident_to_anonymise == 0
    # No audit event was written
    assert audit_log.appended == []


async def test_non_dry_run_calls_mutations_and_writes_audit() -> None:
    anonymiser = FakeIpAnonymiser(audit_to_anonymise=3, incident_to_anonymise=1)
    audit_log = FakeAuditLog()
    job = make_anonymise_old_ips(
        anonymiser=anonymiser, audit_log=audit_log, policy=AnonymisationPolicy()
    )

    result = await job(now=NOW, dry_run=False)

    assert result.dry_run is False
    assert result.affected_count == 4
    assert len(audit_log.appended) == 1
    entry = audit_log.appended[0]
    assert entry.event_type.value == "IP_ANONYMISED"
    assert entry.payload is not None
    assert entry.payload["anonymised_count"] == 4


async def test_cutoff_is_now_minus_72_hours() -> None:
    anonymiser = FakeIpAnonymiser()
    audit_log = FakeAuditLog()
    job = make_anonymise_old_ips(
        anonymiser=anonymiser, audit_log=audit_log, policy=AnonymisationPolicy()
    )

    await job(now=NOW, dry_run=False)

    expected = NOW - timedelta(hours=72)
    assert all(c == expected for c in anonymiser.cutoffs_seen)


async def test_zero_rows_still_writes_audit_event() -> None:
    anonymiser = FakeIpAnonymiser(audit_to_anonymise=0, incident_to_anonymise=0)
    audit_log = FakeAuditLog()
    job = make_anonymise_old_ips(
        anonymiser=anonymiser, audit_log=audit_log, policy=AnonymisationPolicy()
    )

    result = await job(now=NOW, dry_run=False)

    assert result.affected_count == 0
    assert len(audit_log.appended) == 1
    assert audit_log.appended[0].payload["anonymised_count"] == 0  # type: ignore[index]
