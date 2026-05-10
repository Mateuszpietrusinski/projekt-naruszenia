"""Create attachment table.

Revision ID: 202605102000
Revises: 202605101944
Create Date: 2026-05-10 20:00 UTC
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "202605102000"
down_revision: str | Sequence[str] | None = "202605101944"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "attachment",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "incident_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("incident.report_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("filename_original", sa.Text(), nullable=False),
        sa.Column("filename_stored", sa.Text(), nullable=False, unique=True),
        sa.Column("mime_type", sa.Text(), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column(
            "uploaded_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("user.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "is_hidden", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
        sa.CheckConstraint("size_bytes > 0", name="ck_attachment_size_positive"),
    )
    op.create_index("idx_attachment_incident_id", "attachment", ["incident_id"])
    op.create_index("idx_attachment_uploaded_at", "attachment", ["uploaded_at"])
    op.create_index("idx_attachment_is_hidden", "attachment", ["is_hidden"])


def downgrade() -> None:
    op.drop_index("idx_attachment_is_hidden", table_name="attachment")
    op.drop_index("idx_attachment_uploaded_at", table_name="attachment")
    op.drop_index("idx_attachment_incident_id", table_name="attachment")
    op.drop_table("attachment")
