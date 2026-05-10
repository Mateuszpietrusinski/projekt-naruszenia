"""Shared fakes for attachments-slice tests.

All fakes satisfy the slice's driven Protocols structurally. They live
here so unit, integration, and BDD layers share the same primitives.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, cast

from naruszenia.kernel.observability.audit_event import AuditEntry
from naruszenia.kernel.shared_kernel.types import (
    AttachmentId,
    IncidentId,
    Timestamp,
    UserId,
)
from naruszenia.slices.attachments.domain.entities import Attachment


@dataclass
class FakeAttachmentRepository:
    """In-memory store satisfying ``AttachmentRepository``."""

    saved: list[Attachment] = field(default_factory=list)

    async def save(self, attachment: Attachment) -> None:
        self.saved.append(attachment)

    async def list_by_incident(
        self, incident_id: IncidentId, *, include_hidden: bool = False
    ) -> list[Attachment]:
        return [
            a
            for a in self.saved
            if a.incident_id == incident_id and (include_hidden or not a.is_hidden)
        ]

    async def get(
        self, attachment_id: AttachmentId, incident_id: IncidentId
    ) -> Attachment | None:
        for a in self.saved:
            if a.id == attachment_id and a.incident_id == incident_id:
                return a
        return None

    async def count_by_incident(self, incident_id: IncidentId) -> int:
        return sum(1 for a in self.saved if a.incident_id == incident_id)

    async def update_hidden(
        self,
        attachment_id: AttachmentId,
        incident_id: IncidentId,
        is_hidden: bool,
    ) -> Attachment | None:
        for i, a in enumerate(self.saved):
            if a.id == attachment_id and a.incident_id == incident_id:
                updated = a.hidden(is_hidden)
                self.saved[i] = updated
                return updated
        return None


@dataclass
class FakeFileStorage:
    """In-memory blob store satisfying ``FileStorage``."""

    blobs: dict[str, bytes] = field(default_factory=dict)

    async def write(self, path: str, data: bytes) -> None:
        self.blobs[path] = data

    async def read(self, path: str) -> bytes:
        return self.blobs[path]


@dataclass
class FakeMimeValidator:
    """Returns a configured MIME string regardless of bytes."""

    forced: str = "application/pdf"

    def detect(self, data: bytes) -> str:  # noqa: ARG002 — bytes ignored by design
        return self.forced


@dataclass
class FakeAuditLog:
    """Captures appended ``AuditEntry`` instances for assertions."""

    entries: list[AuditEntry] = field(default_factory=list)

    async def append(self, entry: AuditEntry) -> None:
        self.entries.append(entry)


@dataclass
class FakeClock:
    """Frozen UTC clock for deterministic assertions."""

    fixed: datetime = field(
        default_factory=lambda: datetime(2026, 5, 10, 20, 0, 0, tzinfo=UTC)
    )

    def now(self) -> Timestamp:
        return cast(Timestamp, self.fixed)


@dataclass
class FakeIncidentLookup:
    """Resolves only public_ids in its ``mapping``."""

    mapping: dict[str, IncidentId] = field(default_factory=dict)

    async def get_incident_id(self, public_id: str) -> IncidentId | None:
        return self.mapping.get(public_id)


def make_admin_id() -> UserId:
    """Return a deterministic admin user id for tests."""
    import uuid

    return cast(UserId, uuid.UUID("11111111-1111-1111-1111-111111111111"))


def admin_dependency_factory(user: UserId) -> Any:
    """Return a FastAPI-compatible dependency that yields ``user``."""

    def _require_admin() -> UserId:
        return user

    return _require_admin
