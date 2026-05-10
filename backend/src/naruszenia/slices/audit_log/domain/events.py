"""Slice-local audit event type constants.

Supplement the kernel :class:`naruszenia.kernel.observability.audit_event.AuditEventType`
enum without extending it. The kernel ``AuditLog.append`` accepts any
``AuditEntry`` whose ``event_type`` is an ``AuditEventType`` value, and
this enum's values match string-equivalent ``AuditEventType`` members so
they are interchangeable at the storage layer.
"""

from __future__ import annotations

from enum import StrEnum

__all__ = ["AuditLogAuditEventType"]


class AuditLogAuditEventType(StrEnum):
    """Closed set of audit events emitted by audit_log slice jobs.

    Storage layer compatibility: these string values are the same as
    ``AuditEventType.IP_ANONYMISED`` and (newly added) ARCHIVAL_DELETION.
    Using a slice-local enum keeps job code free of raw string literals
    while letting the kernel ``AuditEventType`` enum stay closed.
    """

    IP_ANONYMISED = "IP_ANONYMISED"
    ARCHIVAL_DELETION = "ARCHIVAL_DELETION"
