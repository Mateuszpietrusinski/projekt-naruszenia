"""chore_quality_pass

Bundled schema changes for the `chore-quality-pass` change:

1. Add `incident.version INTEGER NOT NULL DEFAULT 1` so the admin-review
   PATCH endpoint can implement optimistic concurrency (P1.4).
2. (No DDL needed for the two new ``AuditEventType`` values: the column
   is a free-form ``String(64)`` without a CHECK constraint — only the
   Python enum needs updating, which is done in
   ``kernel/observability/audit_event.py``.)

Revision ID: 202605111900
Revises: 202605111540
Create Date: 2026-05-11 19:00 UTC
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202605111900"
down_revision: str | Sequence[str] | None = "202605111540"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add the version column with a backfill default of 1 for existing rows."""
    op.add_column(
        "incident",
        sa.Column(
            "version",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
        ),
    )


def downgrade() -> None:
    """Drop the version column."""
    op.drop_column("incident", "version")
