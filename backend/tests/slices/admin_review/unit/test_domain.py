from __future__ import annotations

import uuid

import pytest

from naruszenia.slices.admin_review.domain.entities import AdminNote
from naruszenia.slices.admin_review.domain.value_objects import (
    AdminId,
    IncidentStatus,
    ListFilter,
    Pagination,
    RiskLevel,
)


def test_pagination_rejects_limit_above_max() -> None:
    with pytest.raises(ValueError, match="limit must be"):
        Pagination(limit=101, offset=0)


def test_pagination_rejects_limit_below_one() -> None:
    with pytest.raises(ValueError, match="limit must be"):
        Pagination(limit=0, offset=0)


def test_pagination_rejects_negative_offset() -> None:
    with pytest.raises(ValueError, match="offset must be"):
        Pagination(limit=10, offset=-1)


def test_pagination_accepts_boundary_values() -> None:
    Pagination(limit=1, offset=0)
    Pagination(limit=100, offset=10_000)


def test_incident_status_values() -> None:
    assert IncidentStatus.SUBMITTED.value == "SUBMITTED"
    assert IncidentStatus.IN_REVIEW.value == "IN_REVIEW"
    assert IncidentStatus.ESCALATED_UODO.value == "ESCALATED_UODO"


def test_risk_level_values() -> None:
    assert RiskLevel.LOW.value == "LOW"
    assert RiskLevel.VERY_HIGH.value == "VERY_HIGH"


def test_admin_id_str_format() -> None:
    u = uuid.uuid4()
    aid = AdminId(value=u)
    assert str(aid) == str(u)


def test_list_filter_default_sort() -> None:
    f = ListFilter()
    assert f.sort_by == "report_date"
    assert f.sort_dir == "desc"
    assert f.status is None
    assert f.risk_level is None


def test_admin_note_all_optional() -> None:
    note = AdminNote()
    assert note.text is None
    assert note.status is None
    assert note.risk_level is None
