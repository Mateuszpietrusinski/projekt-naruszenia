"""Unit tests for ``_validate_business_rules`` PRD-033 + PRD-034 branches.

The two new rules — supervisory-notified-without-date / future date and the
DPO-vs-controller mutual exclusion — are pure functions of the request
record. These tests pin the exception types AND the ``loc`` / ``code``
attributes the HTTP layer maps to the FastAPI 422 envelope.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from naruszenia.kernel.shared_kernel.types import Timestamp
from naruszenia.slices.incident_intake.application.use_cases.submit_incident import (
    _validate_business_rules,
)
from naruszenia.slices.incident_intake.domain.exceptions import (
    ControllerContactRequired,
    DpoContactRequired,
    SupervisoryDateFuture,
    SupervisoryDateRequired,
)
from tests.slices.incident_intake.conftest import FakeIncidentRequest

_NOW: Timestamp = datetime(2026, 5, 10, 12, 0, 0, tzinfo=UTC)  # type: ignore[assignment]


def _base() -> FakeIncidentRequest:
    """Return a valid baseline request — every business rule passes by default."""
    return FakeIncidentRequest()


def test_happy_path_does_not_raise() -> None:
    """Baseline request must satisfy every rule."""
    _validate_business_rules(_base(), _NOW)


# ---------------------------------------------------------------------------
# PRD-033 — supervisory date branch
# ---------------------------------------------------------------------------


def test_supervisory_notified_without_date_raises() -> None:
    """``supervisory_authority_notified=True`` AND date is null → 422."""
    req = replace(
        _base(),
        supervisory_authority_notified=True,
        supervisory_notification_date=None,
    )
    with pytest.raises(SupervisoryDateRequired) as exc_info:
        _validate_business_rules(req, _NOW)
    assert exc_info.value.loc == ("body", "supervisory_notification_date")
    assert exc_info.value.code == "supervisory_date_required"


def test_supervisory_notified_with_future_date_raises() -> None:
    """``supervisory_authority_notified=True`` AND date > today → 422."""
    tomorrow = _NOW.date() + timedelta(days=1)
    req = replace(
        _base(),
        supervisory_authority_notified=True,
        supervisory_notification_date=tomorrow,
    )
    with pytest.raises(SupervisoryDateFuture) as exc_info:
        _validate_business_rules(req, _NOW)
    assert exc_info.value.loc == ("body", "supervisory_notification_date")
    assert exc_info.value.code == "supervisory_date_future"


def test_supervisory_notified_with_today_passes() -> None:
    """Notification on the same day is accepted (not future)."""
    req = replace(
        _base(),
        supervisory_authority_notified=True,
        supervisory_notification_date=_NOW.date(),
    )
    _validate_business_rules(req, _NOW)


def test_supervisory_notified_with_past_date_passes() -> None:
    """Past notification date is accepted (the normal case)."""
    req = replace(
        _base(),
        supervisory_authority_notified=True,
        supervisory_notification_date=date(2026, 5, 1),
    )
    _validate_business_rules(req, _NOW)


def test_supervisory_not_notified_no_date_passes() -> None:
    """``supervisory_authority_notified=False`` makes the date irrelevant."""
    req = replace(
        _base(),
        supervisory_authority_notified=False,
        supervisory_notification_date=None,
    )
    _validate_business_rules(req, _NOW)


# ---------------------------------------------------------------------------
# PRD-034 — DPO vs controller mutual exclusion
# ---------------------------------------------------------------------------


def test_org_has_dpo_without_dpo_email_raises() -> None:
    """``org_has_dpo=True`` AND missing dpo_email → 422 with dpo_email loc."""
    req = replace(
        _base(),
        org_has_dpo=True,
        dpo_name="Jan Inspektor",
        dpo_email=None,
    )
    with pytest.raises(DpoContactRequired) as exc_info:
        _validate_business_rules(req, _NOW)
    assert exc_info.value.loc == ("body", "dpo_email")
    assert exc_info.value.code == "dpo_contact_required"


def test_org_has_dpo_without_dpo_name_raises() -> None:
    """``org_has_dpo=True`` AND missing dpo_name → 422."""
    req = replace(
        _base(),
        org_has_dpo=True,
        dpo_name=None,
        dpo_email="iod@example.com",
    )
    with pytest.raises(DpoContactRequired):
        _validate_business_rules(req, _NOW)


def test_org_has_no_dpo_without_controller_contact_raises() -> None:
    """``org_has_dpo=False`` AND missing controller_contact_email → 422."""
    req = replace(
        _base(),
        org_has_dpo=False,
        dpo_name=None,
        dpo_email=None,
        dpo_phone=None,
        controller_contact_name="Marek Administrator",
        controller_contact_email=None,
    )
    with pytest.raises(ControllerContactRequired) as exc_info:
        _validate_business_rules(req, _NOW)
    assert exc_info.value.loc == ("body", "controller_contact_email")
    assert exc_info.value.code == "controller_contact_required"


def test_org_has_no_dpo_with_controller_contact_passes() -> None:
    """``org_has_dpo=False`` with full controller contact set is accepted."""
    req = replace(
        _base(),
        org_has_dpo=False,
        dpo_name=None,
        dpo_email=None,
        dpo_phone=None,
        controller_contact_name="Marek Administrator",
        controller_contact_email="admin@example.com",
    )
    _validate_business_rules(req, _NOW)


def test_org_has_dpo_with_full_dpo_contact_passes() -> None:
    """``org_has_dpo=True`` with full DPO set is accepted (the baseline)."""
    req = replace(
        _base(),
        org_has_dpo=True,
        dpo_name="Jan Inspektor",
        dpo_email="iod@example.com",
        controller_contact_name=None,
        controller_contact_email=None,
    )
    _validate_business_rules(req, _NOW)
