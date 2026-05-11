"""SQLAlchemy ``Table`` reflections used by admin-review adapters.

This slice does NOT define new tables. It reads the existing ``incident``
(owned by ``incident_intake``) and ``audit_event`` (owned by ``kernel``)
rows via the shared kernel ``metadata`` instance. Both tables are declared
once in their owning module; here we *re-declare* the same column shape
against the shared ``MetaData`` so the slice never imports another slice.

SQLAlchemy treats two ``Table(name, metadata, ...)`` constructions with the
same name + metadata as a single object — the second call is a no-op if
the table is already registered. This pattern lets the slice describe the
columns it needs without importing across slice boundaries.
"""

from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Integer,
    String,
    Table,
    Text,
)
from sqlalchemy.dialects.postgresql import ARRAY, INET, JSONB, UUID

from naruszenia.kernel.persistence.base_metadata import metadata

__all__ = ["audit_event_table", "incident_table"]


# Re-declare the existing ``incident`` table against the shared metadata.
# When the composition root has already imported incident_intake's
# ``models.py`` (which registers this table), ``extend_existing=True`` makes
# this declaration a structural reference rather than a redeclaration.
incident_table: Table = Table(
    "incident",
    metadata,
    Column("report_id", UUID(as_uuid=True), primary_key=True),
    Column("public_id", Text, nullable=False, unique=True),
    Column("report_date", DateTime(timezone=True), nullable=False),
    Column("report_type", Text, nullable=False),
    Column("status", Text, nullable=False),
    Column("version", Integer, nullable=False),
    Column("reporter_anonymous", Boolean, nullable=False),
    Column("reporter_first_name", Text),
    Column("reporter_last_name", Text),
    Column("reporter_email", Text),
    Column("reporter_phone", Text),
    Column("reporter_role", Text),
    Column("reporter_ip", INET),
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
    Column("incident_occurred_date", Date, nullable=False),
    Column("incident_occurred_time", String(length=5)),
    Column("incident_detected_date", Date, nullable=False),
    Column("incident_detected_time", String(length=5)),
    Column("incident_location_system", Text, nullable=False),
    Column("incident_summary", Text, nullable=False),
    Column("incident_description", Text, nullable=False),
    Column("incident_detection_source", Text, nullable=False),
    Column("notification_delay_reason", Text),
    Column("breach_type", ARRAY(Text), nullable=False),
    Column("breach_cause", Text, nullable=False),
    Column("breach_cause_detail", Text),
    Column("malicious_intent", Boolean, nullable=False),
    Column("affected_person_categories", ARRAY(Text), nullable=False),
    Column("affected_data_categories", ARRAY(Text), nullable=False),
    Column("special_categories_art9", Boolean, nullable=False),
    Column("affected_persons_count_estimate", Text, nullable=False),
    Column("affected_records_count_estimate", Text, nullable=False),
    Column("children_involved", Boolean, nullable=False),
    Column("data_encrypted", Boolean, nullable=False),
    Column("data_pseudonymised", Boolean, nullable=False),
    Column("risk_level", Text, nullable=False),
    Column("risk_justification", Text, nullable=False),
    Column("potential_consequences", ARRAY(Text), nullable=False),
    Column("consequences_description", Text, nullable=False),
    Column("subjects_notified", Boolean, nullable=False),
    Column("subjects_notification_reason", Text),
    Column("containment_measures", Text, nullable=False),
    Column("remediation_measures", Text),
    Column("communication_with_subjects", Text),
    Column("supervisory_authority_notified", Boolean, nullable=False),
    Column("supervisory_notification_date", Date),
    Column("consent_data_processing", Boolean, nullable=False),
    Column("declaration_truthfulness", Boolean, nullable=False),
    Column("declaration_date", DateTime(timezone=True), nullable=False),
    extend_existing=True,
)
"""Reference to the existing ``incident`` table from the shared metadata."""


audit_event_table: Table = Table(
    "audit_event",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("incident_id", UUID(as_uuid=True)),
    Column("actor_id", UUID(as_uuid=True)),
    Column("actor_ip", String(length=45)),
    Column("event_type", String(length=64), nullable=False),
    Column("payload", JSONB),
    Column("occurred_at", DateTime(timezone=True), nullable=False),
    extend_existing=True,
)
"""Reference to the existing ``audit_event`` table from the shared metadata."""
