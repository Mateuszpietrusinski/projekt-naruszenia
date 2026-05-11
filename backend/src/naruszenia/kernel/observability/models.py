"""SQLAlchemy table mapping for ``audit_event``.

Belongs to the kernel because the audit log is cross-slice. The table is
registered with the shared ``metadata`` so Alembic autogenerate sees it.
No domain logic lives here — only the column mapping.
"""

from __future__ import annotations

from sqlalchemy import Column, DateTime, ForeignKey, String, Table, func
from sqlalchemy.dialects.postgresql import JSONB, UUID

from naruszenia.kernel.persistence.base_metadata import metadata

__all__ = ["audit_event_table"]


audit_event_table: Table = Table(
    "audit_event",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column(
        "incident_id",
        UUID(as_uuid=True),
        ForeignKey("incident.report_id", ondelete="SET NULL"),
        nullable=True,
    ),
    Column(
        "actor_id", UUID(as_uuid=True), ForeignKey("user.id", ondelete="SET NULL"), nullable=True
    ),
    Column("actor_ip", String(length=45), nullable=True),
    Column("event_type", String(length=64), nullable=False, index=True),
    Column("payload", JSONB, nullable=True),
    Column("occurred_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)
"""``audit_event`` table.

Foreign keys to ``incident`` and ``user`` are nullable + ``ON DELETE SET NULL``
so incident or user removal does not cascade-delete history (compliance).
"""
