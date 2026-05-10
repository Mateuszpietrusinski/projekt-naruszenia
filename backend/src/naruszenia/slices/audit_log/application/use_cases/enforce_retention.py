"""Use case: ``enforce_retention`` — delete rows beyond the retention window.

PRD-025: rows older than ``policy.max_age_days`` are deleted; a row is
appended to ``archival_deletion_log`` and an ``ARCHIVAL_DELETION`` audit
event is written so the deletion is itself documented.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from naruszenia.kernel.observability.audit_event import (
    AuditEntry,
    AuditEventType,
    AuditLog,
)
from naruszenia.slices.audit_log.application.ports.driven import (
    DeletionLogWriter,
    RetentionEnforcer,
)
from naruszenia.slices.audit_log.application.ports.driving import EnforceRetention
from naruszenia.slices.audit_log.domain.events import AuditLogAuditEventType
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

    On non-dry-run: deletes audit_event rows first (FK SET NULL on incident),
    then incident rows; writes a single ``archival_deletion_log`` entry and
    one ``ARCHIVAL_DELETION`` audit event. On dry-run: only counts the
    candidates and returns without mutation.
    """

    async def _run(*, now: datetime, dry_run: bool = False) -> JobResult:
        """Run the retention pass."""
        cutoff = now - timedelta(days=policy.max_age_days)
        if dry_run:
            audit_count = await enforcer.count_old_audit_events(cutoff)
            incident_count = await enforcer.count_old_incidents(cutoff)
            return JobResult(affected_count=audit_count + incident_count, dry_run=True)

        audit_deleted = await enforcer.delete_old_audit_events(cutoff)
        incident_deleted = await enforcer.delete_old_incidents(cutoff)
        total = audit_deleted + incident_deleted

        await log_writer.record(
            DeletionLogEntry(
                deleted_count=total,
                deleted_from="audit_event+incident",
                deletion_date=now,
                retention_period_days=policy.max_age_days,
                executed_by=EXECUTED_BY_SYSTEM,
            ),
        )
        await audit_log.append(
            AuditEntry(
                event_type=AuditEventType(AuditLogAuditEventType.ARCHIVAL_DELETION.value),
                payload={
                    "deleted_count": total,
                    "audit_event_rows": audit_deleted,
                    "incident_rows": incident_deleted,
                    "cutoff": cutoff.isoformat(),
                    "retention_period_days": policy.max_age_days,
                },
            ),
        )
        return JobResult(affected_count=total, dry_run=False)

    return _run
