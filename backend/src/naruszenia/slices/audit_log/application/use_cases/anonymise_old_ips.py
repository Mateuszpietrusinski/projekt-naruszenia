"""Use case: ``anonymise_old_ips`` — NULL-strategy IP anonymisation.

PRD-016 + PRD-035: rows older than ``policy.grace_period_hours`` have their
IP columns set to ``NULL`` (irreversibly anonymous per RODO Art. 4(5)).
"""

from __future__ import annotations

from datetime import datetime, timedelta

from naruszenia.kernel.observability.audit_event import AuditEntry, AuditLog
from naruszenia.slices.audit_log.application.ports.driven import IpAnonymiser
from naruszenia.slices.audit_log.application.ports.driving import AnonymiseOldIps
from naruszenia.slices.audit_log.domain.events import AuditLogAuditEventType
from naruszenia.slices.audit_log.domain.value_objects import (
    AnonymisationPolicy,
    JobResult,
)

__all__ = ["make_anonymise_old_ips"]


def make_anonymise_old_ips(
    *,
    anonymiser: IpAnonymiser,
    audit_log: AuditLog,
    policy: AnonymisationPolicy,
) -> AnonymiseOldIps:
    """Build the ``anonymise_old_ips`` callable.

    On non-dry-run, runs two ``UPDATE ... = NULL`` statements (audit_event,
    incident) and writes one ``IP_ANONYMISED`` audit event recording the
    total affected count. On dry-run, only the SELECT-based counts are
    issued and the audit_log is not touched.
    """

    async def _run(*, now: datetime, dry_run: bool = False) -> JobResult:
        """Run the anonymisation pass."""
        cutoff = now - timedelta(hours=policy.grace_period_hours)
        if dry_run:
            audit_count = await anonymiser.count_stale_audit_events(cutoff)
            incident_count = await anonymiser.count_stale_incidents(cutoff)
            return JobResult(affected_count=audit_count + incident_count, dry_run=True)

        audit_updated = await anonymiser.anonymise_audit_events(cutoff)
        incident_updated = await anonymiser.anonymise_incidents(cutoff)
        total = audit_updated + incident_updated

        # The IP_ANONYMISED string is shared with the kernel AuditEventType so
        # the value space stays uniform. We use AuditEventType.IP_ANONYMISED
        # explicitly to satisfy the AuditEntry.event_type typing constraint.
        from naruszenia.kernel.observability.audit_event import AuditEventType

        await audit_log.append(
            AuditEntry(
                event_type=AuditEventType(AuditLogAuditEventType.IP_ANONYMISED.value),
                payload={
                    "anonymised_count": total,
                    "audit_event_rows": audit_updated,
                    "incident_rows": incident_updated,
                    "cutoff": cutoff.isoformat(),
                },
            ),
        )
        return JobResult(affected_count=total, dry_run=False)

    return _run
