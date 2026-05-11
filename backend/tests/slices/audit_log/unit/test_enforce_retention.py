"""Unit tests for the ``enforce_retention`` use case.

chore-quality-pass P1.5 / design §D4: the retention pass preserves the
``audit_event`` register and only NULLs personal-data columns on stale
incidents. Each processed incident produces one
``ARCHIVAL_PERSONAL_DATA_ERASED`` audit event.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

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


async def test_dry_run_does_not_mutate_or_record() -> None:
    """Dry-run reports candidate count without nulling or logging."""
    enforcer = FakeRetentionEnforcer.with_counts(3)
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
    assert result.affected_count == 3
    assert enforcer.nulled_ids == []
    assert log_writer.entries == []
    assert audit_log.appended == []


async def test_non_dry_run_nulls_each_incident_and_audits() -> None:
    """Non-dry-run path NULLs personal data and appends one audit per incident."""
    incident_ids = [uuid4() for _ in range(2)]
    enforcer = FakeRetentionEnforcer(incident_ids=list(incident_ids))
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
    assert result.affected_count == 2
    # Each incident is processed exactly once.
    assert sorted(enforcer.nulled_ids) == sorted(incident_ids)
    # Run-level ops log is recorded once.
    assert len(log_writer.entries) == 1
    entry = log_writer.entries[0]
    assert entry.deleted_count == 2
    assert entry.executed_by == EXECUTED_BY_SYSTEM
    assert entry.retention_period_days == 365
    assert entry.deleted_from == "incident.personal_data"
    # One audit event of the new type per incident.
    assert len(audit_log.appended) == 2
    for event in audit_log.appended:
        assert event.event_type.value == "ARCHIVAL_PERSONAL_DATA_ERASED"
        assert event.actor_id is None
        assert event.actor_ip is None
        payload = event.payload or {}
        assert isinstance(payload.get("erased_columns"), list)
        assert payload["erased_columns"]  # non-empty


async def test_zero_candidates_writes_run_log_with_zero_count() -> None:
    """Pass with no stale incidents still records the run for operational visibility."""
    enforcer = FakeRetentionEnforcer.with_counts(0)
    log_writer = FakeDeletionLogWriter()
    audit_log = FakeAuditLog()
    job = make_enforce_retention(
        enforcer=enforcer,
        log_writer=log_writer,
        audit_log=audit_log,
        policy=RetentionPolicy(),
    )

    result = await job(now=NOW, dry_run=False)

    assert result.affected_count == 0
    assert len(log_writer.entries) == 1
    assert log_writer.entries[0].deleted_count == 0
    assert audit_log.appended == []  # no incident => no per-incident audit row


async def test_cutoff_is_now_minus_retention_days() -> None:
    """The cutoff handed to the enforcer is ``now - policy.max_age_days``."""
    enforcer = FakeRetentionEnforcer.with_counts(0)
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
