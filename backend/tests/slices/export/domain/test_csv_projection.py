"""Unit tests for :func:`row_from_snapshot` and ``HEADER_ROW``."""

from __future__ import annotations

from naruszenia.slices.export.domain.csv_projection import (
    CSV_COLUMNS,
    HEADER_ROW,
    row_from_snapshot,
)
from tests.slices.export.conftest import make_snapshot


def test_header_row_matches_prd_014_column_order() -> None:
    expected = (
        "public_id,status,report_type,report_date,incident_occurred_date,"
        "reporter_email,affected_persons_count,breach_type,risk_level,"
        "supervisory_authority_notified"
    )
    assert expected == HEADER_ROW
    assert len(CSV_COLUMNS) == 10


def test_identified_report_keeps_actual_email() -> None:
    snapshot = make_snapshot(report_type="IDENTIFIED", reporter_email="admin@example.org")
    row = row_from_snapshot(snapshot)
    assert row.reporter_email == "admin@example.org"


def test_anonymous_report_renders_anonymous_placeholder() -> None:
    snapshot = make_snapshot(report_type="ANONYMOUS", reporter_email=None)
    row = row_from_snapshot(snapshot)
    assert row.reporter_email == "[anonymous]"


def test_identified_report_with_missing_email_renders_anonymous_placeholder() -> None:
    """A missing email collapses to the same placeholder — privacy-safe default."""
    snapshot = make_snapshot(report_type="IDENTIFIED", reporter_email=None)
    row = row_from_snapshot(snapshot)
    assert row.reporter_email == "[anonymous]"


def test_multi_value_breach_type_joins_with_semicolons() -> None:
    snapshot = make_snapshot(breach_type=("CONFIDENTIALITY", "INTEGRITY"))
    row = row_from_snapshot(snapshot)
    assert row.breach_type == "CONFIDENTIALITY;INTEGRITY"


def test_single_value_breach_type_renders_without_separators() -> None:
    snapshot = make_snapshot(breach_type=("AVAILABILITY",))
    row = row_from_snapshot(snapshot)
    assert row.breach_type == "AVAILABILITY"


def test_missing_affected_persons_count_renders_as_empty_string() -> None:
    snapshot = make_snapshot(affected_persons_count=None)
    row = row_from_snapshot(snapshot)
    assert row.affected_persons_count == ""


def test_affected_persons_count_renders_as_integer_string() -> None:
    snapshot = make_snapshot(affected_persons_count=42)
    row = row_from_snapshot(snapshot)
    assert row.affected_persons_count == "42"


def test_boolean_supervisory_notified_renders_true_lowercase() -> None:
    snapshot = make_snapshot(supervisory_authority_notified=True)
    row = row_from_snapshot(snapshot)
    assert row.supervisory_authority_notified == "true"


def test_boolean_supervisory_not_notified_renders_false_lowercase() -> None:
    snapshot = make_snapshot(supervisory_authority_notified=False)
    row = row_from_snapshot(snapshot)
    assert row.supervisory_authority_notified == "false"


def test_report_date_renders_iso_8601_utc() -> None:
    snapshot = make_snapshot()
    row = row_from_snapshot(snapshot)
    assert row.report_date.startswith("2026-05-10T12:00:00")


def test_missing_incident_occurred_date_renders_empty_string() -> None:
    snapshot = make_snapshot()
    # rebuild with None for occurred_date
    snapshot_no_occ = type(snapshot)(  # frozen — reconstruct via the dataclass
        public_id=snapshot.public_id,
        status=snapshot.status,
        report_type=snapshot.report_type,
        report_date=snapshot.report_date,
        incident_occurred_date=None,
        discovery_date=snapshot.discovery_date,
        reporter_email=snapshot.reporter_email,
        affected_persons_count=snapshot.affected_persons_count,
        person_categories=snapshot.person_categories,
        data_categories=snapshot.data_categories,
        special_categories=snapshot.special_categories,
        breach_type=snapshot.breach_type,
        breach_cause=snapshot.breach_cause,
        breach_cause_detail=snapshot.breach_cause_detail,
        description=snapshot.description,
        risk_level=snapshot.risk_level,
        risk_justification=snapshot.risk_justification,
        potential_consequences=snapshot.potential_consequences,
        remedial_actions_taken=snapshot.remedial_actions_taken,
        remedial_actions_planned=snapshot.remedial_actions_planned,
        supervisory_authority_notified=snapshot.supervisory_authority_notified,
        data_subjects_notified=snapshot.data_subjects_notified,
    )
    row = row_from_snapshot(snapshot_no_occ)
    assert row.incident_occurred_date == ""


def test_public_id_preserved_verbatim() -> None:
    snapshot = make_snapshot(public_id="AHE-2026-077")
    row = row_from_snapshot(snapshot)
    assert row.public_id == "AHE-2026-077"


def test_status_and_risk_level_preserved_verbatim() -> None:
    snapshot = make_snapshot(status="IN_REVIEW", risk_level="MEDIUM")
    row = row_from_snapshot(snapshot)
    assert row.status == "IN_REVIEW"
    assert row.risk_level == "MEDIUM"
