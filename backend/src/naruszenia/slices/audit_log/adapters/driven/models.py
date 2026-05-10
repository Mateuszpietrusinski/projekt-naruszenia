"""SQLAlchemy table mapping for ``archival_deletion_log``.

The slice owns this table. Foreign keys to ``audit_event`` or ``incident``
are intentionally absent — those rows are deleted by the time a row is
inserted here, so a FK would be either constantly broken or require
``ON DELETE CASCADE`` defeating the audit purpose.
"""

from __future__ import annotations

from sqlalchemy import Column, Index, Integer, Table, Text
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID

from naruszenia.kernel.persistence.base_metadata import metadata

__all__ = ["archival_deletion_log_table"]


archival_deletion_log_table: Table = Table(
    "archival_deletion_log",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("deleted_count", Integer, nullable=False),
    Column("deleted_from", Text, nullable=False),
    Column("deletion_date", TIMESTAMP(timezone=True), nullable=False),
    Column("retention_period_days", Integer, nullable=False),
    Column("executed_by", Text, nullable=False),
    Index("idx_archival_deletion_log_date", "deletion_date"),
)
"""``archival_deletion_log`` — append-only retention-audit table.

Intentionally has no FK to ``audit_event`` / ``incident``: those rows are
gone by the time a row is inserted here. ``executed_by`` is plain ``TEXT``
to allow ``"system"`` alongside admin UUIDs without sentinel admin rows.
"""
