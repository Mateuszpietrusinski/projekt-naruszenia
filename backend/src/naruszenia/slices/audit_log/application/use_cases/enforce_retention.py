"""Use case: ``enforce_retention`` — null personal-data columns on stale incidents.

chore-quality-pass P1.5 / design §D4: the retention pass preserves the
``audit_event`` register (RODO Art. 33 ust. 5 — the breach register
outlives the personal data) and only NULLs the personal-data columns on
``incident``. For each affected incident, one
``ARCHIVAL_PERSONAL_DATA_ERASED`` audit event is appended with the list
of erased column names so a future auditor can verify the scope of
erasure without consulting the code.

A single ``archival_deletion_log`` row is still recorded per scheduled
run (ops metadata about the job itself, not per-incident).
"""

from __future__ import annotations

from datetime import datetime, timedelta

from naruszenia.kernel.observability.audit_event import (
    AuditEntry,
    AuditEventType,
    AuditLog,
)
from naruszenia.kernel.shared_kernel.types import IncidentId
from naruszenia.slices.audit_log.application.ports.driven import (
    DeletionLogWriter,
    RetentionEnforcer,
)
from naruszenia.slices.audit_log.application.ports.driving import EnforceRetention
from naruszenia.slices.audit_log.domain.value_objects import (
    DeletionLogEntry,
    JobResult,
    RetentionPolicy,
)

__all__ = ["EXECUTED_BY_SYSTEM", "make_enforce_retention"]


EXECUTED_BY_SYSTEM = "system"
"""Marker stored in ``archival_deletion_log.executed_by`` for scheduler runs."""


def make_enforce_retention(
    *,
    enforcer: RetentionEnforcer,
    log_writer: DeletionLogWriter,
    audit_log: AuditLog,
    policy: RetentionPolicy,
) -> EnforceRetention:
    """Build the ``enforce_retention`` callable.

    Non-dry-run flow:
      1. Find every incident older than ``policy.max_age_days``.
      2. For each, NULL the personal-data columns (no row deletion).
      3. Append one ``ARCHIVAL_PERSONAL_DATA_ERASED`` audit event per
         processed incident carrying ``{"erased_columns": [...]}``, with
         ``actor_id=None`` and ``actor_ip=None`` (system action).
      4. Record one ``archival_deletion_log`` row capturing the run.

    Dry-run flow: only count the candidates and return without mutation.
    No ``archival_deletion_log`` entry is written and no audit event is
    appended (P1.5 spec scenario "Retention dry-run reports the planned
    diff without writing").
    """

    async def _run(*, now: datetime, dry_run: bool = False) -> JobResult:
        """Run the retention pass."""
        cutoff = now - timedelta(days=policy.max_age_days)
        candidates = await enforcer.find_old_incident_ids(cutoff)
        if dry_run:
            return JobResult(affected_count=len(candidates), dry_run=True)

        for incident_id in candidates:
            erased = await enforcer.null_personal_data(incident_id)
            await audit_log.append(
                AuditEntry(
                    event_type=AuditEventType.ARCHIVAL_PERSONAL_DATA_ERASED,
                    incident_id=IncidentId(incident_id),
                    actor_id=None,
                    actor_ip=None,
                    payload={"erased_columns": list(erased)},
                ),
            )

        await log_writer.record(
            DeletionLogEntry(
                deleted_count=len(candidates),
                deleted_from="incident.personal_data",
                deletion_date=now,
                retention_period_days=policy.max_age_days,
                executed_by=EXECUTED_BY_SYSTEM,
            ),
        )
        return JobResult(affected_count=len(candidates), dry_run=False)

    return _run
