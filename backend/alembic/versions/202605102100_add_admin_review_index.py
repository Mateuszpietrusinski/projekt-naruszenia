"""Add composite index on incident(status, report_date) for admin-review list filter.

Revision ID: 202605102100
Revises: 20260510_1900
Create Date: 2026-05-10 21:00:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "202605102100"
down_revision: str | Sequence[str] | None = "20260510_1900"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "idx_incident_status_report_date",
        "incident",
        ["status", "report_date"],
    )


def downgrade() -> None:
    op.drop_index("idx_incident_status_report_date", table_name="incident")
