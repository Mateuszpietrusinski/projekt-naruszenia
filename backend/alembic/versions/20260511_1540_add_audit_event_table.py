"""add_audit_event_table

Creates the cross-slice ``audit_event`` table that lives in the kernel
observability module. Every slice mutation (incident submission, status
change, note add, attachment upload, export, IP anonymisation, admin
login) writes one row here within the same transaction as the action.

Foreign keys to ``incident`` and ``user`` are nullable + ``ON DELETE
SET NULL`` so removing an incident or admin does NOT cascade-delete
audit history — that history must survive regulatory inspection per
Art. 33 ust. 5 RODO + PRD-019/020.

Revision ID: 202605111540
Revises: 9bc99f15eca8
Create Date: 2026-05-11 15:40 UTC
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "202605111540"
down_revision: str | Sequence[str] | None = "9bc99f15eca8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the audit_event table + supporting indexes."""
    op.create_table(
        "audit_event",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "incident_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("incident.report_id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "actor_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("user.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("actor_ip", sa.String(length=45), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("payload", postgresql.JSONB, nullable=True),
        sa.Column(
            "occurred_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ix_audit_event_event_type",
        "audit_event",
        ["event_type"],
        unique=False,
    )
    op.create_index(
        "ix_audit_event_incident_id_occurred_at",
        "audit_event",
        ["incident_id", "occurred_at"],
        unique=False,
    )


def downgrade() -> None:
    """Drop the audit_event table + its indexes."""
    op.drop_index("ix_audit_event_incident_id_occurred_at", table_name="audit_event")
    op.drop_index("ix_audit_event_event_type", table_name="audit_event")
    op.drop_table("audit_event")
