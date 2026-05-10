from __future__ import annotations

from datetime import UTC
from uuid import UUID

from naruszenia.kernel.observability.audit_event import AuditEntry, AuditEventType


def test_default_id_is_valid_uuid() -> None:
    e = AuditEntry(event_type=AuditEventType.INCIDENT_CREATED)
    assert isinstance(e.id, UUID)
    assert e.id.version == 4


def test_default_occurred_at_is_timezone_aware_utc() -> None:
    e = AuditEntry(event_type=AuditEventType.INCIDENT_CREATED)
    assert e.occurred_at.tzinfo is not None
    assert e.occurred_at.utcoffset() == UTC.utcoffset(e.occurred_at)


def test_two_entries_with_same_explicit_fields_have_distinct_ids() -> None:
    a = AuditEntry(event_type=AuditEventType.STATUS_CHANGED)
    b = AuditEntry(event_type=AuditEventType.STATUS_CHANGED)
    assert a.id != b.id
    assert a != b


def test_event_type_string_values() -> None:
    assert AuditEventType.INCIDENT_CREATED.value == "INCIDENT_CREATED"
    assert AuditEventType.ADMIN_LOGIN_FAILED.value == "ADMIN_LOGIN_FAILED"
    assert AuditEventType.IP_ANONYMISED.value == "IP_ANONYMISED"
