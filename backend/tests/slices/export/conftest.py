"""Shared fakes + snapshot factory for export-slice tests.

All fakes satisfy the slice's driven Protocols structurally. Reused by
the domain unit tests, the application unit tests, the acceptance test,
and the BDD step definitions so behaviour is consistent across layers.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import cast

from naruszenia.kernel.observability.audit_event import AuditEntry
from naruszenia.kernel.shared_kernel.types import Timestamp, UserId
from naruszenia.slices.export.domain.value_objects import (
    IncidentSnapshot,
    UodoDraftDocument,
)


@dataclass
class FakeAuditLog:
    """Captures appended ``AuditEntry`` instances for assertions."""

    entries: list[AuditEntry] = field(default_factory=list)

    async def append(self, entry: AuditEntry) -> None:
        self.entries.append(entry)


@dataclass
class FrozenClock:
    """Frozen UTC clock for deterministic assertions."""

    fixed: datetime = field(default_factory=lambda: datetime(2026, 5, 11, 14, 22, 0, tzinfo=UTC))

    def now(self) -> Timestamp:
        return cast(Timestamp, self.fixed)


@dataclass
class FakeIncidentReader:
    """In-memory ``IncidentReader`` for unit + acceptance layers."""

    snapshots: dict[str, IncidentSnapshot] = field(default_factory=dict)

    async def read(self, public_id: str) -> IncidentSnapshot | None:
        return self.snapshots.get(public_id)


@dataclass
class FakeIncidentLister:
    """In-memory ``IncidentLister`` yielding snapshots in insertion order."""

    snapshots: list[IncidentSnapshot] = field(default_factory=list)

    def list_all(self) -> AsyncIterator[IncidentSnapshot]:
        async def _gen() -> AsyncIterator[IncidentSnapshot]:
            for snap in self.snapshots:
                yield snap

        return _gen()


@dataclass
class FakePdfRenderer:
    """Captures the last ``UodoDraftDocument`` and returns canned bytes."""

    output: bytes = b"%PDF-1.4 fake-pdf-bytes"
    received: list[UodoDraftDocument] = field(default_factory=list)

    async def render(self, document: UodoDraftDocument) -> bytes:
        self.received.append(document)
        return self.output


def make_admin_id(value: str = "11111111-1111-1111-1111-111111111111") -> UserId:
    """Return a deterministic admin user id for tests."""
    return cast(UserId, uuid.UUID(value))


def make_snapshot(
    *,
    public_id: str = "AHE-2026-042",
    status: str = "SUBMITTED",
    report_type: str = "IDENTIFIED",
    reporter_email: str | None = "dpo@example.org",
    affected_persons_count: int | None = 250,
    breach_type: tuple[str, ...] = ("CONFIDENTIALITY",),
    risk_level: str = "HIGH",
    supervisory_authority_notified: bool = False,
    report_date: datetime | None = None,
    incident_occurred_date: datetime | None = None,
    discovery_date: datetime | None = None,
    person_categories: tuple[str, ...] = ("EMPLOYEES",),
    data_categories: tuple[str, ...] = ("IDENTIFIERS", "CONTACT"),
    special_categories: bool = False,
    breach_cause: str = "HUMAN_ERROR",
    breach_cause_detail: str | None = "Email sent to wrong recipient",
    description: str = "A confidentiality breach due to misaddressed email.",
    risk_justification: str = "Large recipient list; sensitive PII.",
    potential_consequences: tuple[str, ...] = ("IDENTITY_THEFT",),
    remedial_actions_taken: str | None = "Recall request sent.",
    remedial_actions_planned: str | None = "Mandatory training Q3.",
    data_subjects_notified: bool = False,
) -> IncidentSnapshot:
    """Return a fully-populated :class:`IncidentSnapshot` for tests."""
    report_dt = report_date or datetime(2026, 5, 10, 12, 0, tzinfo=UTC)
    occurred_dt = incident_occurred_date or datetime(2026, 5, 9, 9, 0, tzinfo=UTC)
    discovery_dt = discovery_date or datetime(2026, 5, 10, 8, 0, tzinfo=UTC)
    return IncidentSnapshot(
        public_id=public_id,
        status=status,
        report_type=report_type,
        report_date=cast(Timestamp, report_dt),
        incident_occurred_date=cast(Timestamp, occurred_dt),
        discovery_date=cast(Timestamp, discovery_dt),
        reporter_email=reporter_email,
        affected_persons_count=affected_persons_count,
        person_categories=person_categories,
        data_categories=data_categories,
        special_categories=special_categories,
        breach_type=breach_type,
        breach_cause=breach_cause,
        breach_cause_detail=breach_cause_detail,
        description=description,
        risk_level=risk_level,
        risk_justification=risk_justification,
        potential_consequences=potential_consequences,
        remedial_actions_taken=remedial_actions_taken,
        remedial_actions_planned=remedial_actions_planned,
        supervisory_authority_notified=supervisory_authority_notified,
        data_subjects_notified=data_subjects_notified,
    )
