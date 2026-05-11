"""Shared fakes for audit-log slice tests."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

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
    """Fake matching the chore-quality-pass P1.5 ``RetentionEnforcer`` shape.

    Pre-seeded incident ids returned by ``find_old_incident_ids``; the
    nulled-columns list returned by ``null_personal_data`` is configurable
    via ``erased_columns_per_call`` (defaults to a one-element placeholder
    list so it is non-empty for assertion purposes).
    """

    incident_ids: list[UUID] = field(default_factory=list)
    erased_columns_per_call: list[str] = field(
        default_factory=lambda: [
            "reporter_first_name",
            "reporter_last_name",
            "reporter_email",
        ]
    )
    cutoffs_seen: list[datetime] = field(default_factory=list)
    nulled_ids: list[UUID] = field(default_factory=list)

    async def find_old_incident_ids(self, older_than: datetime) -> list[UUID]:
        self.cutoffs_seen.append(older_than)
        return list(self.incident_ids)

    async def null_personal_data(self, incident_id: UUID) -> list[str]:
        self.nulled_ids.append(incident_id)
        return list(self.erased_columns_per_call)

    @classmethod
    def with_counts(cls, incident_count: int) -> FakeRetentionEnforcer:
        """Construct an enforcer pre-seeded with ``incident_count`` random ids."""
        return cls(incident_ids=[uuid4() for _ in range(incident_count)])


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
