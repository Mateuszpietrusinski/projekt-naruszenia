"""Shared fakes for audit-log slice tests."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from naruszenia.kernel.observability.audit_event import AuditEntry
from naruszenia.slices.audit_log.domain.projections import AuditEventView
from naruszenia.slices.audit_log.domain.value_objects import (
    AuditFilter,
    DeletionLogEntry,
)


@dataclass
class FakeAuditEventReader:
    rows: list[AuditEventView] = field(default_factory=list)

    async def list(self, filter: AuditFilter) -> list[AuditEventView]:
        matched = self._matches(filter)
        offset = filter.offset or 0
        limit = filter.limit
        if limit is None:
            return matched[offset:]
        return matched[offset : offset + limit]

    async def count(self, filter: AuditFilter) -> int:
        return len(self._matches(filter))

    def _matches(self, filter: AuditFilter) -> list[AuditEventView]:
        items = self.rows
        if filter.event_type is not None:
            items = [i for i in items if i.event_type == filter.event_type]
        if filter.incident_id is not None:
            items = [i for i in items if i.incident_id == filter.incident_id]
        if filter.actor_id is not None:
            items = [i for i in items if i.actor_id == filter.actor_id]
        if filter.date_from is not None:
            items = [i for i in items if i.occurred_at >= filter.date_from]
        if filter.date_to is not None:
            items = [i for i in items if i.occurred_at <= filter.date_to]
        return sorted(items, key=lambda i: i.occurred_at, reverse=True)


@dataclass
class FakeAuditLog:
    appended: list[AuditEntry] = field(default_factory=list)

    async def append(self, entry: AuditEntry) -> None:
        self.appended.append(entry)


@dataclass
class FakeIpAnonymiser:
    """Counter-backed ``IpAnonymiser``; records older_than for assertions."""

    audit_to_anonymise: int = 0
    incident_to_anonymise: int = 0
    audit_stale_count: int = 0
    incident_stale_count: int = 0
    cutoffs_seen: list[datetime] = field(default_factory=list)

    async def anonymise_audit_events(self, older_than: datetime) -> int:
        self.cutoffs_seen.append(older_than)
        return self.audit_to_anonymise

    async def anonymise_incidents(self, older_than: datetime) -> int:
        self.cutoffs_seen.append(older_than)
        return self.incident_to_anonymise

    async def count_stale_audit_events(self, older_than: datetime) -> int:
        self.cutoffs_seen.append(older_than)
        return self.audit_stale_count

    async def count_stale_incidents(self, older_than: datetime) -> int:
        self.cutoffs_seen.append(older_than)
        return self.incident_stale_count


@dataclass
class FakeRetentionEnforcer:
    audit_to_delete: int = 0
    incident_to_delete: int = 0
    audit_old_count: int = 0
    incident_old_count: int = 0
    cutoffs_seen: list[datetime] = field(default_factory=list)

    async def delete_old_audit_events(self, older_than: datetime) -> int:
        self.cutoffs_seen.append(older_than)
        return self.audit_to_delete

    async def delete_old_incidents(self, older_than: datetime) -> int:
        self.cutoffs_seen.append(older_than)
        return self.incident_to_delete

    async def count_old_audit_events(self, older_than: datetime) -> int:
        self.cutoffs_seen.append(older_than)
        return self.audit_old_count

    async def count_old_incidents(self, older_than: datetime) -> int:
        self.cutoffs_seen.append(older_than)
        return self.incident_old_count


@dataclass
class FakeDeletionLogWriter:
    entries: list[DeletionLogEntry] = field(default_factory=list)

    async def record(self, entry: DeletionLogEntry) -> None:
        self.entries.append(entry)


@dataclass
class FakeClock:
    fixed: datetime

    def now(self) -> datetime:
        return self.fixed


__all__ = [
    "FakeAuditEventReader",
    "FakeAuditLog",
    "FakeClock",
    "FakeDeletionLogWriter",
    "FakeIpAnonymiser",
    "FakeRetentionEnforcer",
]


# Suppress unused-import for defaultdict / Any (kept for symmetry with future fakes).
_ = (defaultdict, Any)
