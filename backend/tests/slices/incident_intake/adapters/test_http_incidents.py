"""HTTP adapter tests using FastAPI ``TestClient`` and a fake use case."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from naruszenia.kernel.shared_kernel.types import PublicId
from naruszenia.slices.incident_intake.adapters.driving.http import (
    IntakeConfig,
    make_incident_router,
)
from naruszenia.slices.incident_intake.application.ports.driving import (
    IncidentSubmitResult,
    NewIncidentRequest,
)
from naruszenia.slices.incident_intake.domain.enums import ReportStatus, RiskLevel
from naruszenia.slices.incident_intake.domain.exceptions import (
    BreachCauseDetailMissing,
)


@dataclass
class FakeUseCase:
    """In-test stub for the SubmitIncident driving callable."""

    public_id: str = "AHE-2026-001"
    raises: Exception | None = None
    last_request: NewIncidentRequest | None = None

    async def __call__(self, request: NewIncidentRequest) -> IncidentSubmitResult:
        self.last_request = request
        if self.raises is not None:
            raise self.raises
        return IncidentSubmitResult(
            public_id=cast(PublicId, self.public_id),
            status=ReportStatus.SUBMITTED,
            computed_risk_level=RiskLevel.MEDIUM,
        )


def _build_client(use_case: FakeUseCase) -> TestClient:
    app = FastAPI()
    router = make_incident_router(
        use_case=use_case,  # type: ignore[arg-type]
        config=IntakeConfig(rate_limit_per_minute=10),
        limiter=None,
    )
    app.include_router(router)
    return TestClient(app)


def _valid_payload(**overrides: Any) -> dict[str, Any]:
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
        "risk_justification": (
            "Contact data of ~120 customers exposed for under 24h; no exfiltration evidence."
        ),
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


def test_201_happy_path_returns_public_id() -> None:
    use_case = FakeUseCase()
    client = _build_client(use_case)

    response = client.post("/api/incidents", json=_valid_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["public_id"] == "AHE-2026-001"
    assert body["status"] == "SUBMITTED"
    assert body["computed_risk_level"] == "MEDIUM"


def test_422_missing_breach_type() -> None:
    client = _build_client(FakeUseCase())
    payload = _valid_payload()
    del payload["breach_type"]
    r = client.post("/api/incidents", json=payload)
    assert r.status_code == 422


def test_422_negative_count() -> None:
    client = _build_client(FakeUseCase())
    r = client.post(
        "/api/incidents",
        json=_valid_payload(affected_persons_count_estimate="-1"),
    )
    assert r.status_code == 422


def test_422_consent_false() -> None:
    client = _build_client(FakeUseCase())
    r = client.post("/api/incidents", json=_valid_payload(consent_data_processing=False))
    assert r.status_code == 422


def test_422_declaration_false() -> None:
    client = _build_client(FakeUseCase())
    r = client.post("/api/incidents", json=_valid_payload(declaration_truthfulness=False))
    assert r.status_code == 422


def test_422_from_domain_exception_breach_cause_detail_missing() -> None:
    use_case = FakeUseCase(raises=BreachCauseDetailMissing("breach_cause_detail required"))
    client = _build_client(use_case)
    r = client.post("/api/incidents", json=_valid_payload(breach_cause="OTHER"))
    assert r.status_code == 422
    detail = r.json()["detail"]
    assert isinstance(detail, list)
    assert detail[0]["loc"] == ["body", "breach_cause_detail"]
    assert detail[0]["type"] == "breach_cause_detail_required"
    assert detail[0]["msg"] == "breach_cause_detail required"


def test_response_does_not_leak_internal_uuid() -> None:
    client = _build_client(FakeUseCase())
    r = client.post("/api/incidents", json=_valid_payload())
    body = r.json()
    assert "report_id" not in body
    assert "reporter_ip" not in body


def test_extra_fields_rejected_to_prevent_mass_assignment() -> None:
    client = _build_client(FakeUseCase())
    payload = _valid_payload()
    payload["status"] = "ESCALATED_UODO"  # attempt to set system field
    r = client.post("/api/incidents", json=payload)
    assert r.status_code == 422


@pytest.mark.parametrize("forbidden_field", ["report_id", "public_id", "report_date"])
def test_extra_system_fields_in_request_rejected(forbidden_field: str) -> None:
    client = _build_client(FakeUseCase())
    payload = _valid_payload()
    payload[forbidden_field] = "spoofed"
    r = client.post("/api/incidents", json=payload)
    assert r.status_code == 422
