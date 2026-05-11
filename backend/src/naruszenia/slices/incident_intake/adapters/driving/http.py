"""FastAPI router exposing ``POST /api/incidents``.

The router is constructed by :func:`make_incident_router` from values
provided by the composition root: the ``SubmitIncident`` driving callable,
an :class:`IntakeConfig` (rate-limit policy), and a ``slowapi.Limiter``.
The router never reads ``Settings`` or environment variables directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from naruszenia.slices.incident_intake.adapters.driving.schemas import (
    IncidentCreateRequest,
    SubmitIncidentResponse,
)
from naruszenia.slices.incident_intake.application.ports.driving import (
    NewIncidentRequest,
    SubmitIncident,
)
from naruszenia.slices.incident_intake.domain.exceptions import IncidentValidationError

__all__ = ["IntakeConfig", "make_incident_router"]


@dataclass(frozen=True)
class IntakeConfig:
    """Per-deployment configuration handed to the router by composition.

    Attributes:
        rate_limit_per_minute: Integer cap on submissions per IP per minute.
            The ``slowapi`` limit string is derived from this value as
            ``f"{rate_limit_per_minute}/minute"``.
    """

    rate_limit_per_minute: int = 10

    @property
    def rate_limit_string(self) -> str:
        """Return the slowapi limit string for this configuration."""
        return f"{self.rate_limit_per_minute}/minute"


def _request_to_protocol(
    payload: IncidentCreateRequest, client_ip: str | None
) -> NewIncidentRequest:
    """Adapt the Pydantic model into a value satisfying ``NewIncidentRequest``.

    The Pydantic model already structurally matches the Protocol; this
    helper attaches the server-side ``reporter_ip`` (extracted from the
    HTTP request) and returns the model as the Protocol type.
    """
    payload_dict: dict[str, Any] = payload.model_dump()
    payload_dict["reporter_ip"] = client_ip
    return _ProtocolBag(**payload_dict)


@dataclass
class _ProtocolBag:
    """Internal value object that satisfies ``NewIncidentRequest`` structurally.

    Built from the validated Pydantic payload plus the server-supplied
    ``reporter_ip``. Kept private — callers always go through the use case.
    """

    report_type: Any
    reporter_anonymous: bool
    reporter_first_name: str | None
    reporter_last_name: str | None
    reporter_email: str | None
    reporter_phone: str | None
    reporter_role: Any
    reporter_ip: str | None
    org_name: str
    org_regon: str | None
    org_nip: str | None
    org_address: str | None
    org_has_dpo: bool
    dpo_name: str | None
    dpo_email: str | None
    dpo_phone: str | None
    controller_contact_name: str | None
    controller_contact_email: str | None
    incident_occurred_date: Any
    incident_occurred_time: str | None
    incident_detected_date: Any
    incident_detected_time: str | None
    incident_location_system: str
    incident_summary: str
    incident_description: str
    incident_detection_source: Any
    notification_delay_reason: str | None
    breach_type: list[Any]
    breach_cause: Any
    breach_cause_detail: str | None
    malicious_intent: bool
    affected_person_categories: list[Any]
    affected_data_categories: list[Any]
    special_categories_art9: bool
    affected_persons_count_estimate: str
    affected_records_count_estimate: str
    children_involved: bool
    data_encrypted: bool
    data_pseudonymised: bool
    risk_justification: str
    potential_consequences: list[Any]
    consequences_description: str
    subjects_notified: bool
    subjects_notification_reason: str | None
    containment_measures: str
    remediation_measures: str | None
    communication_with_subjects: str | None
    supervisory_authority_notified: bool
    supervisory_notification_date: Any
    consent_data_processing: bool
    declaration_truthfulness: bool


def make_incident_router(
    *,
    use_case: SubmitIncident,
    config: IntakeConfig,
    limiter: Any | None = None,
) -> APIRouter:
    """Build the public ``/api/incidents`` router.

    Args:
        use_case: The driving callable obtained from
            ``make_submit_incident``. Held by closure inside the route.
        config: Rate-limit policy from the composition root.
        limiter: Optional ``slowapi.Limiter`` instance. When ``None``, no
            rate-limit decoration is applied — useful for tests that
            substitute a fake limiter or want to exercise other behaviour.

    Returns:
        A ready-to-mount :class:`APIRouter` with ``POST /api/incidents``.
    """
    router = APIRouter(prefix="/api", tags=["incident-intake"])

    async def submit_incident(
        request: Request,
        payload: IncidentCreateRequest,
    ) -> JSONResponse:
        """Accept a breach report; return ``201`` with the generated public id."""
        client_ip = request.client.host if request.client else None
        protocol_request = _request_to_protocol(payload, client_ip)
        try:
            result = await use_case(protocol_request)
        except IncidentValidationError as exc:
            raise HTTPException(
                status_code=422,
                detail=[
                    {
                        "loc": list(exc.loc),
                        "msg": str(exc),
                        "type": exc.code,
                    }
                ],
            ) from exc

        body = SubmitIncidentResponse(
            public_id=str(result.public_id),
            status=result.status.value,
            computed_risk_level=result.computed_risk_level.value,
        )
        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content=jsonable_encoder(body),
        )

    if limiter is not None:
        submit_incident = limiter.limit(config.rate_limit_string)(submit_incident)

    router.add_api_route(
        "/incidents",
        submit_incident,
        methods=["POST"],
        status_code=status.HTTP_201_CREATED,
        response_model=SubmitIncidentResponse,
    )
    return router
