"""Acceptance test for the incident-intake slice.

Covers: PRD-001, PRD-002, PRD-003, PRD-004, PRD-005, PRD-012, PRD-016, PRD-017,
        PRD-022, PRD-029, PRD-030, PRD-031, PRD-032.

Exercises the full HTTP → use case → repository → event-publisher chain
against in-memory fakes. A real-DB integration test (Group 7 of
``tasks.md``) is deferred until PostgreSQL is wired into CI.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any, cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from naruszenia.kernel.shared_kernel.events import DomainEvent
from naruszenia.kernel.shared_kernel.types import Timestamp
from naruszenia.slices.incident_intake.adapters.driving.http import (
    IntakeConfig,
    make_incident_router,
)
from naruszenia.slices.incident_intake.application.use_cases.submit_incident import (
    make_submit_incident,
)
from naruszenia.slices.incident_intake.domain.entities import IncidentReport
from naruszenia.slices.incident_intake.domain.events import IncidentSubmitted

pytestmark = pytest.mark.acceptance


@dataclass
class FakeRepo:
    saved: list[IncidentReport] = field(default_factory=list)
    sequences: dict[int, int] = field(default_factory=dict)

    async def save(self, report: IncidentReport) -> IncidentReport:
        self.saved.append(report)
        return report

    async def next_sequence(self, year: int) -> int:
        self.sequences[year] = self.sequences.get(year, 0) + 1
        return self.sequences[year]


@dataclass
class FakeEvents:
    published: list[DomainEvent] = field(default_factory=list)

    def publish(self, event: DomainEvent) -> None:
        self.published.append(event)


@dataclass
class FakeClock:
    fixed: datetime = field(default_factory=lambda: datetime(2026, 5, 10, 12, 0, 0, tzinfo=UTC))

    def now(self) -> Timestamp:
        return cast(Timestamp, self.fixed)


def _payload(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "report_type": "COMPLETE",
        "reporter_anonymous": True,
        "reporter_first_name": None,
        "reporter_last_name": None,
        "reporter_email": None,
        "reporter_phone": None,
        "reporter_role": None,
        "org_name": "Acme Sp. z o.o.",
        "org_regon": "012345678",
        "org_nip": "1234567890",
        "org_address": "ul. Testowa 1",
        "org_has_dpo": True,
        "dpo_name": "Jan Inspektor",
        "dpo_email": "iod@example.com",
        "dpo_phone": "+48123456789",
        "controller_contact_name": None,
        "controller_contact_email": None,
        "incident_occurred_date": str(date(2026, 5, 8)),
        "incident_occurred_time": "10:30",
        "incident_detected_date": str(date(2026, 5, 9)),
        "incident_detected_time": "11:00",
        "incident_location_system": "CRM database server",
        "incident_summary": "Unauthorized access to customer records",
        "incident_description": "An actor obtained read access via a misconfigured backup endpoint.",
        "incident_detection_source": "INTERNAL_AUDIT",
        "notification_delay_reason": None,
        "breach_type": ["CONFIDENTIALITY"],
        "breach_cause": "HUMAN_ERROR",
        "breach_cause_detail": None,
        "malicious_intent": False,
        "affected_person_categories": ["CUSTOMERS"],
        "affected_data_categories": ["CONTACT"],
        "special_categories_art9": False,
        "affected_persons_count_estimate": "120",
        "affected_records_count_estimate": "150",
        "children_involved": False,
        "data_encrypted": False,
        "data_pseudonymised": False,
        "risk_justification": "Contact data of ~120 customers; under 24h exposure window.",
        "potential_consequences": ["REPUTATIONAL_DAMAGE"],
        "consequences_description": "Possible spam targeting; no immediate financial risk.",
        "subjects_notified": True,
        "subjects_notification_reason": None,
        "containment_measures": "Backup endpoint reconfigured and access tokens rotated.",
        "remediation_measures": None,
        "communication_with_subjects": None,
        "supervisory_authority_notified": False,
        "supervisory_notification_date": None,
        "consent_data_processing": True,
        "declaration_truthfulness": True,
    }
    body.update(overrides)
    return body


def _build(repo: FakeRepo, events: FakeEvents, clock: FakeClock) -> TestClient:
    use_case = make_submit_incident(repo=repo, events=events, clock=clock)
    app = FastAPI()
    app.include_router(
        make_incident_router(
            use_case=use_case,
            config=IntakeConfig(rate_limit_per_minute=10),
            limiter=None,
        )
    )
    return TestClient(app)


def test_anonymous_submission_round_trip() -> None:
    """End-to-end: POST → 201 → DB row → IncidentSubmitted event."""
    repo, events, clock = FakeRepo(), FakeEvents(), FakeClock()
    client = _build(repo, events, clock)

    response = client.post("/api/incidents", json=_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["public_id"].startswith("AHE-2026-")
    assert body["status"] == "SUBMITTED"
    assert len(repo.saved) == 1
    assert repo.saved[0].reporter_email is None
    assert any(isinstance(e, IncidentSubmitted) for e in events.published)


def test_identified_submission_persists_email() -> None:
    repo, events, clock = FakeRepo(), FakeEvents(), FakeClock()
    client = _build(repo, events, clock)

    response = client.post(
        "/api/incidents",
        json=_payload(
            reporter_anonymous=False,
            reporter_first_name="Anna",
            reporter_last_name="Kowalska",
            reporter_email="anna.kowalska@example.com",
            reporter_role="EMPLOYEE",
        ),
    )

    assert response.status_code == 201
    assert repo.saved[0].reporter_email == "anna.kowalska@example.com"


def test_health_data_yields_high_or_very_high_risk() -> None:
    repo, events, clock = FakeRepo(), FakeEvents(), FakeClock()
    client = _build(repo, events, clock)

    response = client.post(
        "/api/incidents",
        json=_payload(
            affected_data_categories=["HEALTH"],
            affected_persons_count_estimate="1500",
            special_categories_art9=True,
        ),
    )

    assert response.status_code == 201
    assert response.json()["computed_risk_level"] in {"HIGH", "VERY_HIGH"}


def test_reporter_ip_is_persisted_for_anonymisation_job() -> None:
    """PRD-016: reporter_ip must be persisted on submit; the 72h anonymisation
    scheduler runs separately."""
    repo, events, clock = FakeRepo(), FakeEvents(), FakeClock()
    client = _build(repo, events, clock)

    client.post("/api/incidents", json=_payload())

    assert repo.saved[0].reporter_ip is not None
