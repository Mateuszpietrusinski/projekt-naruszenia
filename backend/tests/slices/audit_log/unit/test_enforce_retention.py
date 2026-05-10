from __future__ import annotations

from datetime import UTC, datetime, timedelta

from naruszenia.slices.audit_log.application.use_cases.enforce_retention import (
    EXECUTED_BY_SYSTEM,
    make_enforce_retention,
)
from naruszenia.slices.audit_log.domain.value_objects import RetentionPolicy
from tests.slices.audit_log.conftest import (
    FakeAuditLog,
    FakeDeletionLogWriter,
    FakeRetentionEnforcer,
)

NOW = datetime(2026, 5, 10, 12, 0, tzinfo=UTC)


async def test_dry_run_does_not_delete_or_record() -> None:
    enforcer = FakeRetentionEnforcer(audit_old_count=5, incident_old_count=2)
    log_writer = FakeDeletionLogWriter()
    audit_log = FakeAuditLog()
    job = make_enforce_retention(
        enforcer=enforcer,
        log_writer=log_writer,
        audit_log=audit_log,
        policy=RetentionPolicy(),
    )

    result = await job(now=NOW, dry_run=True)

    assert result.dry_run is True
    assert result.affected_count == 7
    assert enforcer.audit_to_delete == 0
    assert enforcer.incident_to_delete == 0
    assert log_writer.entries == []
    assert audit_log.appended == []


async def test_non_dry_run_deletes_logs_and_audits() -> None:
    enforcer = FakeRetentionEnforcer(audit_to_delete=4, incident_to_delete=1)
    log_writer = FakeDeletionLogWriter()
    audit_log = FakeAuditLog()
    job = make_enforce_retention(
        enforcer=enforcer,
        log_writer=log_writer,
        audit_log=audit_log,
        policy=RetentionPolicy(),
    )

    result = await job(now=NOW, dry_run=False)

    assert result.dry_run is False
    assert result.affected_count == 5
    assert len(log_writer.entries) == 1
    entry = log_writer.entries[0]
    assert entry.deleted_count == 5
    assert entry.executed_by == EXECUTED_BY_SYSTEM
    assert entry.retention_period_days == 365
    assert len(audit_log.appended) == 1
    assert audit_log.appended[0].event_type.value == "ARCHIVAL_DELETION"


async def test_cutoff_is_now_minus_retention_days() -> None:
    enforcer = FakeRetentionEnforcer()
    log_writer = FakeDeletionLogWriter()
    audit_log = FakeAuditLog()
    job = make_enforce_retention(
        enforcer=enforcer,
        log_writer=log_writer,
        audit_log=audit_log,
        policy=RetentionPolicy(max_age_days=30),
    )

    await job(now=NOW, dry_run=False)

    expected = NOW - timedelta(days=30)
    assert all(c == expected for c in enforcer.cutoffs_seen)
