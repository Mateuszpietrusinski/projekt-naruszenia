"""Smoke BDD test that verifies pytest-bdd wiring.

Bound scenarios are tagged with ``@pytest.mark.bdd`` so they appear in the
``-m bdd`` selection. Real scenarios will live next to their slice's
features once OpenSpec changes start landing.
"""

from __future__ import annotations

import pytest
from pytest_bdd import given, scenarios, then, when

pytestmark = pytest.mark.bdd

scenarios("smoke.feature")


@given("an empty list of incidents", target_fixture="incidents")
def given_empty_incident_list() -> list[str]:
    return []


@when("a single incident is appended")
def append_one(incidents: list[str]) -> None:
    incidents.append("first")


@then("the list contains exactly one incident")
def list_has_one(incidents: list[str]) -> None:
    assert len(incidents) == 1
