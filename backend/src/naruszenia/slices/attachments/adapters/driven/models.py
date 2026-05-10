"""SQLAlchemy ``Table`` for ``attachment``.

Registered with :data:`naruszenia.kernel.persistence.base_metadata.metadata`
so Alembic autogenerate sees this table alongside ``incident``,
``user``, and ``audit_event``. Pure mapping — no domain logic.
"""

from __future__ import annotations

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Table,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID

from naruszenia.kernel.persistence.base_metadata import metadata

__all__ = ["attachment_table"]


attachment_table: Table = Table(
    "attachment",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column(
        "incident_id",
        UUID(as_uuid=True),
        ForeignKey("incident.report_id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("filename_original", Text, nullable=False),
    Column("filename_stored", Text, nullable=False, unique=True),
    Column("mime_type", Text, nullable=False),
    Column("size_bytes", BigInteger, nullable=False),
    Column(
        "uploaded_by",
        UUID(as_uuid=True),
        ForeignKey("user.id", ondelete="SET NULL"),
        nullable=True,
    ),
    Column("uploaded_at", DateTime(timezone=True), nullable=False),
    Column("is_hidden", Boolean, nullable=False, server_default="false"),
    CheckConstraint("size_bytes > 0", name="ck_attachment_size_positive"),
    Index("idx_attachment_incident_id", "incident_id"),
    Index("idx_attachment_uploaded_at", "uploaded_at"),
    Index("idx_attachment_is_hidden", "is_hidden"),
)
