from __future__ import annotations

import dataclasses

import pytest

from naruszenia.slices.audit_log.domain.value_objects import (
    AnonymisationPolicy,
    AuditFilter,
    JobResult,
    RetentionPolicy,
)


def test_audit_filter_is_frozen() -> None:
    f = AuditFilter()
    with pytest.raises(dataclasses.FrozenInstanceError):
        f.limit = 99  # type: ignore[misc]


def test_retention_policy_defaults_to_365_days() -> None:
    assert RetentionPolicy().max_age_days == 365


def test_anonymisation_policy_defaults_to_72_hours() -> None:
    assert AnonymisationPolicy().grace_period_hours == 72


def test_job_result_preserves_dry_run_flag() -> None:
    assert JobResult(affected_count=0, dry_run=True).dry_run is True
    assert JobResult(affected_count=10, dry_run=False).dry_run is False
