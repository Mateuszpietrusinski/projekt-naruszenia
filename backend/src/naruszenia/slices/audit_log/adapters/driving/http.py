"""FastAPI router exposing the audit-log read endpoints.

Two endpoints, both admin-only via the supplied JWT dependency:

- ``GET /api/audit-events`` — paginated, filtered JSON list.
- ``GET /api/audit-events.csv`` — same filter, CSV bytes.

The composition root provides the use-case callables and the
``require_admin`` dependency through :class:`AuditLogDependencies`.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from naruszenia.slices.audit_log.adapters.driving.schemas import (
    AuditEventItemResponse,
    AuditEventListResponse,
)
from naruszenia.slices.audit_log.application.ports.driving import (
    ExportAuditEvents,
    ListAuditEvents,
)
from naruszenia.slices.audit_log.domain.exceptions import AuditFilterValidationError
from naruszenia.slices.audit_log.domain.value_objects import AuditFilter

__all__ = ["AuditLogDependencies", "build_audit_log_router"]


def _ensure_utc(value: datetime | None) -> datetime | None:
    """Attach UTC tzinfo to naive datetimes parsed from query params."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value


@dataclass(frozen=True)
class AuditLogDependencies:
    """Bundle of callables wired by the composition root.

    Attributes:
        list_events: Driving callable for the JSON list endpoint.
        export_events: Driving callable for the CSV endpoint.
        require_admin: FastAPI dependency that yields the current admin id
            (or raises 401 if no/invalid JWT). Its return value is unused
            by the audit-log endpoints — the dependency runs only for its
            side effect of authenticating the caller.
    """

    list_events: ListAuditEvents
    export_events: ExportAuditEvents
    require_admin: Callable[..., Any]


def build_audit_log_router(deps: AuditLogDependencies) -> APIRouter:
    """Construct the audit-log router with all endpoints registered."""
    router = APIRouter(prefix="/api/audit-events", tags=["audit-log"])

    def _list_events_dep() -> ListAuditEvents:
        return deps.list_events

    def _export_events_dep() -> ExportAuditEvents:
        return deps.export_events

    @router.get(
        "",
        response_model=AuditEventListResponse,
        status_code=status.HTTP_200_OK,
        summary="List audit events",
        description=(
            "Return a filtered, paginated list of audit events. Admin-only "
            "(JWT required). Filters: event_type, incident_id, actor_id, "
            "date_from, date_to. Pagination: limit (default 50, max 200), "
            "offset (default 0). PRD-019 + PRD-020."
        ),
        responses={
            401: {"description": "Missing or invalid JWT."},
            422: {"description": "Inconsistent filter parameters."},
        },
    )
    async def list_audit_events_endpoint(
        _admin: Any = Depends(deps.require_admin),  # noqa: B008 — FastAPI idiom
        list_use_case: ListAuditEvents = Depends(_list_events_dep),  # noqa: B008
        event_type: str | None = Query(default=None),
        incident_id: UUID | None = Query(default=None),  # noqa: B008
        actor_id: UUID | None = Query(default=None),  # noqa: B008
        date_from: datetime | None = Query(default=None),  # noqa: B008
        date_to: datetime | None = Query(default=None),  # noqa: B008
        limit: int = Query(default=50, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
    ) -> AuditEventListResponse:
        """Handle ``GET /api/audit-events``."""
        filter = AuditFilter(
            event_type=event_type,
            incident_id=incident_id,
            actor_id=actor_id,
            date_from=_ensure_utc(date_from),
            date_to=_ensure_utc(date_to),
            limit=limit,
            offset=offset,
        )
        try:
            events, total = await list_use_case(filter=filter)
        except AuditFilterValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc
        items = [
            AuditEventItemResponse(
                id=e.id,
                event_type=e.event_type,
                actor_id=e.actor_id,
                actor_ip=e.actor_ip,
                incident_id=e.incident_id,
                payload=e.payload,
                occurred_at=e.occurred_at,
            )
            for e in events
        ]
        return AuditEventListResponse(items=items, total=total, limit=limit, offset=offset)

    @router.get(
        ".csv",
        status_code=status.HTTP_200_OK,
        summary="Export audit events as CSV",
        description=(
            "Return all audit events matching the filter as a CSV download. "
            "Admin-only. Pagination parameters are accepted for API symmetry "
            "but ignored — the export is unbounded. PRD-019 + PRD-020."
        ),
        responses={
            401: {"description": "Missing or invalid JWT."},
            422: {"description": "Inconsistent filter parameters."},
        },
    )
    async def export_audit_events_endpoint(
        _admin: Any = Depends(deps.require_admin),  # noqa: B008
        export_use_case: ExportAuditEvents = Depends(_export_events_dep),  # noqa: B008
        event_type: str | None = Query(default=None),
        incident_id: UUID | None = Query(default=None),  # noqa: B008
        actor_id: UUID | None = Query(default=None),  # noqa: B008
        date_from: datetime | None = Query(default=None),  # noqa: B008
        date_to: datetime | None = Query(default=None),  # noqa: B008
    ) -> Response:
        """Handle ``GET /api/audit-events.csv``."""
        filter = AuditFilter(
            event_type=event_type,
            incident_id=incident_id,
            actor_id=actor_id,
            date_from=date_from,
            date_to=date_to,
            limit=None,
            offset=None,
        )
        try:
            body = await export_use_case(filter=filter)
        except AuditFilterValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc
        return Response(
            content=body,
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="audit-events.csv"'},
        )

    return router
