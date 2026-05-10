"""Create incident table.

Revision ID: 20260510_1900
Revises:
Create Date: 2026-05-10 19:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260510_1900"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "incident",
        sa.Column("report_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("public_id", sa.Text(), nullable=False, unique=True),
        sa.Column("report_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("report_type", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default="SUBMITTED"),
        sa.Column("reporter_anonymous", sa.Boolean(), nullable=False),
        sa.Column("reporter_first_name", sa.Text()),
        sa.Column("reporter_last_name", sa.Text()),
        sa.Column("reporter_email", sa.Text()),
        sa.Column("reporter_phone", sa.Text()),
        sa.Column("reporter_role", sa.Text()),
        sa.Column("reporter_ip", postgresql.INET()),
        sa.Column("org_name", sa.Text(), nullable=False),
        sa.Column("org_regon", sa.Text()),
        sa.Column("org_nip", sa.Text()),
        sa.Column("org_address", sa.Text()),
        sa.Column("org_has_dpo", sa.Boolean(), nullable=False),
        sa.Column("dpo_name", sa.Text()),
        sa.Column("dpo_email", sa.Text()),
        sa.Column("dpo_phone", sa.Text()),
        sa.Column("controller_contact_name", sa.Text()),
        sa.Column("controller_contact_email", sa.Text()),
        sa.Column("incident_occurred_date", sa.Date(), nullable=False),
        sa.Column("incident_occurred_time", sa.String(length=5)),
        sa.Column("incident_detected_date", sa.Date(), nullable=False),
        sa.Column("incident_detected_time", sa.String(length=5)),
        sa.Column("incident_location_system", sa.Text(), nullable=False),
        sa.Column("incident_summary", sa.Text(), nullable=False),
        sa.Column("incident_description", sa.Text(), nullable=False),
        sa.Column("incident_detection_source", sa.Text(), nullable=False),
        sa.Column("notification_delay_reason", sa.Text()),
        sa.Column("breach_type", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("breach_cause", sa.Text(), nullable=False),
        sa.Column("breach_cause_detail", sa.Text()),
        sa.Column("malicious_intent", sa.Boolean(), nullable=False),
        sa.Column(
            "affected_person_categories",
            postgresql.ARRAY(sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "affected_data_categories",
            postgresql.ARRAY(sa.Text()),
            nullable=False,
        ),
        sa.Column("special_categories_art9", sa.Boolean(), nullable=False),
        sa.Column("affected_persons_count_estimate", sa.Text(), nullable=False),
        sa.Column("affected_records_count_estimate", sa.Text(), nullable=False),
        sa.Column("children_involved", sa.Boolean(), nullable=False),
        sa.Column("data_encrypted", sa.Boolean(), nullable=False),
        sa.Column("data_pseudonymised", sa.Boolean(), nullable=False),
        sa.Column("risk_level", sa.Text(), nullable=False),
        sa.Column("risk_justification", sa.Text(), nullable=False),
        sa.Column(
            "potential_consequences",
            postgresql.ARRAY(sa.Text()),
            nullable=False,
        ),
        sa.Column("consequences_description", sa.Text(), nullable=False),
        sa.Column("subjects_notified", sa.Boolean(), nullable=False),
        sa.Column("subjects_notification_reason", sa.Text()),
        sa.Column("containment_measures", sa.Text(), nullable=False),
        sa.Column("remediation_measures", sa.Text()),
        sa.Column("communication_with_subjects", sa.Text()),
        sa.Column("supervisory_authority_notified", sa.Boolean(), nullable=False),
        sa.Column("supervisory_notification_date", sa.Date()),
        sa.Column("consent_data_processing", sa.Boolean(), nullable=False),
        sa.Column("declaration_truthfulness", sa.Boolean(), nullable=False),
        sa.Column("declaration_date", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("idx_incident_status", "incident", ["status"])
    op.create_index("idx_incident_report_date", "incident", ["report_date"])
    op.create_index("idx_incident_public_id", "incident", ["public_id"])
    op.create_index(
        "idx_incident_reporter_ip_notnull",
        "incident",
        ["report_date"],
        postgresql_where=sa.text("reporter_ip IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("idx_incident_reporter_ip_notnull", table_name="incident")
    op.drop_index("idx_incident_public_id", table_name="incident")
    op.drop_index("idx_incident_report_date", table_name="incident")
    op.drop_index("idx_incident_status", table_name="incident")
    op.drop_table("incident")
