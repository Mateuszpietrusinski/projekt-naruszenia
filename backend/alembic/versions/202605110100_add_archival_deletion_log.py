"""add_archival_deletion_log

Creates the ``archival_deletion_log`` table owned by the audit-log slice.
Each row records one retention-job execution: how many rows were deleted,
when, under which retention window, and by whom (``"system"`` for
scheduler-driven runs). The table has no foreign keys — the audit_event
and incident rows it documents are gone by the time a row is inserted.

Revision ID: 202605110100
Revises: 202605101944
Create Date: 2026-05-11 01:00 UTC
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "202605110100"
down_revision: str | Sequence[str] | None = "202605101944"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "archival_deletion_log",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("deleted_count", sa.Integer(), nullable=False),
        sa.Column("deleted_from", sa.Text(), nullable=False),
        sa.Column("deletion_date", postgresql.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("retention_period_days", sa.Integer(), nullable=False),
        sa.Column("executed_by", sa.Text(), nullable=False),
    )
    op.create_index(
        "idx_archival_deletion_log_date",
        "archival_deletion_log",
        ["deletion_date"],
    )


def downgrade() -> None:
    op.drop_index("idx_archival_deletion_log_date", table_name="archival_deletion_log")
    op.drop_table("archival_deletion_log")
