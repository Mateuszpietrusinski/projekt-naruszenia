"""SQLAlchemy ``Table`` definition for the ``incident`` row.

Uses :data:`naruszenia.kernel.persistence.base_metadata.metadata` so Alembic
autogenerate sees this table alongside ``audit_event`` (kernel) and any
other slice tables. Pure mapping — no domain logic.
"""

from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Index,
    Integer,
    String,
    Table,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, INET, UUID

from naruszenia.kernel.persistence.base_metadata import metadata

__all__ = ["incident_table"]


incident_table: Table = Table(
    "incident",
    metadata,
    # Section A
    Column("report_id", UUID(as_uuid=True), primary_key=True),
    Column("public_id", Text, nullable=False, unique=True),
    Column("report_date", DateTime(timezone=True), nullable=False),
    Column("report_type", Text, nullable=False),
    Column("status", Text, nullable=False, server_default="SUBMITTED"),
    # chore-quality-pass P1.4: optimistic-concurrency row counter. Defaults to
    # 1 on every newly inserted incident; the admin-review PATCH endpoint
    # increments it inside the same UPDATE that mutates the row.
    Column("version", Integer, nullable=False, server_default=text("1")),
    # Section B
    Column("reporter_anonymous", Boolean, nullable=False),
    Column("reporter_first_name", Text),
    Column("reporter_last_name", Text),
    Column("reporter_email", Text),
    Column("reporter_phone", Text),
    Column("reporter_role", Text),
    Column("reporter_ip", INET),
    # Section C
    Column("org_name", Text, nullable=False),
    Column("org_regon", Text),
    Column("org_nip", Text),
    Column("org_address", Text),
    Column("org_has_dpo", Boolean, nullable=False),
    Column("dpo_name", Text),
    Column("dpo_email", Text),
    Column("dpo_phone", Text),
    Column("controller_contact_name", Text),
    Column("controller_contact_email", Text),
    # Section D
    Column("incident_occurred_date", Date, nullable=False),
    Column("incident_occurred_time", String(length=5)),
    Column("incident_detected_date", Date, nullable=False),
    Column("incident_detected_time", String(length=5)),
    Column("incident_location_system", Text, nullable=False),
    Column("incident_summary", Text, nullable=False),
    Column("incident_description", Text, nullable=False),
    Column("incident_detection_source", Text, nullable=False),
    Column("notification_delay_reason", Text),
    # Section E
    Column("breach_type", ARRAY(Text), nullable=False),
    Column("breach_cause", Text, nullable=False),
    Column("breach_cause_detail", Text),
    Column("malicious_intent", Boolean, nullable=False),
    # Section F
    Column("affected_person_categories", ARRAY(Text), nullable=False),
    Column("affected_data_categories", ARRAY(Text), nullable=False),
    Column("special_categories_art9", Boolean, nullable=False),
    Column("affected_persons_count_estimate", Text, nullable=False),
    Column("affected_records_count_estimate", Text, nullable=False),
    Column("children_involved", Boolean, nullable=False),
    Column("data_encrypted", Boolean, nullable=False),
    Column("data_pseudonymised", Boolean, nullable=False),
    # Section G
    Column("risk_level", Text, nullable=False),
    Column("risk_justification", Text, nullable=False),
    Column("potential_consequences", ARRAY(Text), nullable=False),
    Column("consequences_description", Text, nullable=False),
    Column("subjects_notified", Boolean, nullable=False),
    Column("subjects_notification_reason", Text),
    # Section H
    Column("containment_measures", Text, nullable=False),
    Column("remediation_measures", Text),
    Column("communication_with_subjects", Text),
    Column("supervisory_authority_notified", Boolean, nullable=False),
    Column("supervisory_notification_date", Date),
    # Section J
    Column("consent_data_processing", Boolean, nullable=False),
    Column("declaration_truthfulness", Boolean, nullable=False),
    Column("declaration_date", DateTime(timezone=True), nullable=False),
    Index("idx_incident_status", "status"),
    Index("idx_incident_report_date", "report_date"),
    Index("idx_incident_public_id", "public_id"),
    Index(
        "idx_incident_reporter_ip_notnull",
        "report_date",
        postgresql_where=Column("reporter_ip").isnot(None),
    ),
)
