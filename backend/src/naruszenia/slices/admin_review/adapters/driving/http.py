"""FastAPI router for the admin-review HTTP surface.

Builds an ``APIRouter`` with four routes. Authentication is enforced via the
``Depends(require_admin)`` dependency which calls the kernel ``decode_access``
function and converts a successful claim verification into an :class:`AdminId`.
JWT failure raises ``HTTPException(401)`` with a distinct ``detail`` per
failure mode so the BDD scenarios can assert the cause.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Coroutine
from dataclasses import asdict, dataclass
from datetime import date
from typing import Annotated, Any

import jwt
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from naruszenia.kernel.security.tokens import JwtConfig, decode_access
from naruszenia.slices.admin_review.adapters.driving.schemas import (
    AuditEventSchema,
    AuditTimelineResponse,
    IncidentDetailSchema,
    IncidentListResponse,
    IncidentSummarySchema,
    PatchIncidentRequest,
)
from naruszenia.slices.admin_review.application.ports.driving import (
    ListIncidents,
    ShowAuditTimeline,
    ShowIncident,
    UpdateIncident,
)
from naruszenia.slices.admin_review.domain.entities import AdminNote
from naruszenia.slices.admin_review.domain.exceptions import (
    IncidentNotFound,
    NoteTextTooLong,
    SupervisoryDateInFuture,
    SupervisoryDateRequired,
)
from naruszenia.slices.admin_review.domain.value_objects import (
    AdminId,
    IncidentStatus,
    ListFilter,
    Pagination,
    RiskLevel,
)

__all__ = ["AdminReviewConfig", "make_admin_review_router"]


@dataclass(frozen=True)
class AdminReviewConfig:
    """Per-deployment configuration for the admin-review router.

    Attributes:
        jwt_config: The kernel :class:`JwtConfig` shared with the auth slice.
            Composition root passes the same instance to both so token
            signatures are mutually verifiable.
    """

    jwt_config: JwtConfig


_bearer = HTTPBearer(auto_error=False)


def _build_require_admin(
    config: AdminReviewConfig,
) -> Callable[..., Coroutine[Any, Any, AdminId]]:
    """Construct the FastAPI dependency that verifies an admin access token."""

    async def require_admin(
        credentials: Annotated[
            HTTPAuthorizationCredentials | None, Depends(_bearer)
        ] = None,
    ) -> AdminId:
        """Verify the bearer token and return an :class:`AdminId`."""
        if credentials is None or not credentials.credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="missing_or_invalid_token",
            )
        try:
            claims = decode_access(credentials.credentials, config.jwt_config)
        except jwt.ExpiredSignatureError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="token_expired",
            ) from exc
        except jwt.InvalidSignatureError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="invalid_token_signature",
            ) from exc
        except jwt.PyJWTError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="missing_or_invalid_token",
            ) from exc

        try:
            admin_uuid = uuid.UUID(claims.sub)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="invalid_token_subject",
            ) from exc
        return AdminId(value=admin_uuid)

    return require_admin


def make_admin_review_router(
    *,
    list_incidents: ListIncidents,
    show_incident: ShowIncident,
    update_incident: UpdateIncident,
    show_audit: ShowAuditTimeline,
    config: AdminReviewConfig,
) -> APIRouter:
    """Build the ``APIRouter`` for ``/api/incidents`` admin endpoints.

    Each route declares ``Depends(require_admin)`` so an invalid/missing JWT
    returns HTTP 401 before any use-case logic runs.
    """
    router = APIRouter(prefix="/api/incidents", tags=["admin-review"])
    require_admin = _build_require_admin(config)

    @router.get("", response_model=IncidentListResponse)
    async def list_route(
        _admin: Annotated[AdminId, Depends(require_admin)],
        status_filter: Annotated[IncidentStatus | None, Query(alias="status")] = None,
        risk_level: Annotated[RiskLevel | None, Query()] = None,
        date_from: Annotated[date | None, Query()] = None,
        date_to: Annotated[date | None, Query()] = None,
        reporter_email: Annotated[str | None, Query()] = None,
        sort_by: Annotated[str, Query(pattern="^(report_date|status)$")] = "report_date",
        sort_dir: Annotated[str, Query(pattern="^(asc|desc)$")] = "desc",
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
        offset: Annotated[int, Query(ge=0)] = 0,
    ) -> IncidentListResponse:
        """Return a filtered, paginated list of incident summaries."""
        filter_ = ListFilter(
            status=status_filter,
            risk_level=risk_level,
            date_from=date_from,
            date_to=date_to,
            reporter_email=reporter_email,
            sort_by=sort_by,
            sort_dir=sort_dir,
        )
        pagination = Pagination(limit=limit, offset=offset)
        items, total = await list_incidents(filter=filter_, pagination=pagination)
        summaries = [IncidentSummarySchema.model_validate(asdict(it)) for it in items]
        return IncidentListResponse(
            items=summaries,
            total=total,
            returned=len(summaries),
            offset=offset,
        )

    @router.get("/{public_id}", response_model=IncidentDetailSchema)
    async def show_route(
        public_id: str,
        _admin: Annotated[AdminId, Depends(require_admin)],
    ) -> IncidentDetailSchema:
        """Return the full detail of one incident, including the audit timeline."""
        try:
            detail = await show_incident(public_id)
        except IncidentNotFound as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"incident '{public_id}' not found",
            ) from exc
        return _detail_to_schema(detail)

    @router.patch("/{public_id}", response_model=IncidentDetailSchema)
    async def patch_route(
        public_id: str,
        body: PatchIncidentRequest,
        request: Request,
        admin: Annotated[AdminId, Depends(require_admin)],
    ) -> IncidentDetailSchema:
        """Apply a PATCH mutation and return the refreshed detail."""
        note = AdminNote(
            text=body.internal_note,
            status=body.status,
            risk_level=body.risk_level,
            supervisory_authority_notified=body.supervisory_authority_notified,
            supervisory_notification_date=body.supervisory_notification_date,
        )
        actor_ip = request.client.host if request.client is not None else None
        try:
            detail = await update_incident(
                public_id=public_id,
                note=note,
                actor=admin,
                actor_ip=actor_ip,
            )
        except IncidentNotFound as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"incident '{public_id}' not found",
            ) from exc
        except SupervisoryDateRequired as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "field": "supervisory_notification_date",
                    "error": "required when supervisory_authority_notified is true",
                },
            ) from exc
        except SupervisoryDateInFuture as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "field": "supervisory_notification_date",
                    "error": "must not be in the future",
                },
            ) from exc
        except NoteTextTooLong as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"field": "internal_note", "error": "exceeds 2000 chars"},
            ) from exc
        return _detail_to_schema(detail)

    @router.get("/{public_id}/audit", response_model=AuditTimelineResponse)
    async def audit_route(
        public_id: str,
        _admin: Annotated[AdminId, Depends(require_admin)],
    ) -> AuditTimelineResponse:
        """Return the read-only audit timeline for one incident."""
        try:
            timeline = await show_audit(public_id)
        except IncidentNotFound as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"incident '{public_id}' not found",
            ) from exc
        return AuditTimelineResponse(
            items=[AuditEventSchema.model_validate(asdict(t)) for t in timeline]
        )

    return router


def _detail_to_schema(detail: Any) -> IncidentDetailSchema:
    """Serialise a domain :class:`IncidentDetail` into the wire schema."""
    payload = asdict(detail)
    payload["audit_timeline"] = [
        AuditEventSchema.model_validate(t) for t in payload["audit_timeline"]
    ]
    return IncidentDetailSchema.model_validate(payload)
