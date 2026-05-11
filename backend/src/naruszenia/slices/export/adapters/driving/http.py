"""FastAPI router for the export slice.

Two admin-only endpoints:

* ``GET  /api/incidents/export.csv`` — streaming CSV register dump.
* ``GET  /api/incidents/{public_id}/export-uodo-draft.pdf`` — per-incident
  UODO ZSI PDF draft.

The router is constructed by :func:`build_export_router` from
collaborators wired by the composition root. The router never reads
``Settings`` or environment variables itself.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import StreamingResponse

from naruszenia.kernel.shared_kernel.types import UserId
from naruszenia.slices.export.application.ports.driving import (
    ExportRegisterCsv,
    ExportUodoDraftPdf,
)
from naruszenia.slices.export.domain.exceptions import IncidentNotFound

__all__ = ["ExportConfig", "ExportDependencies", "build_export_router"]


@dataclass(frozen=True)
class ExportConfig:
    """Per-deployment configuration for the export router.

    Empty for v1 — kept as a frozen dataclass so future fields (e.g.
    rate limits per export type) can be added without changing the
    factory signature.
    """


@dataclass(frozen=True)
class ExportDependencies:
    """Use-case callables + identity dependency wired by composition.

    The composition root assembles concrete callables that satisfy the
    two driving Protocols and passes them in alongside the admin-auth
    dependency.

    Attributes:
        export_register_csv: Driving callable for the CSV register dump.
        export_uodo_draft_pdf: Driving callable for the per-incident PDF.
        require_admin: Callable returning :data:`UserId` for the
            authenticated admin. Typed ``Any`` because FastAPI's
            :class:`Depends` machinery accepts any callable.
    """

    export_register_csv: ExportRegisterCsv
    export_uodo_draft_pdf: ExportUodoDraftPdf
    require_admin: Any


def _public_id_param(public_id: str) -> str:
    """Reject path-traversal characters in ``public_id`` early."""
    if "/" in public_id or ".." in public_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="invalid_public_id",
        )
    return public_id


def _csv_filename() -> str:
    """Return the ``incident-register-<UTC-date>.csv`` filename."""
    return f"incident-register-{datetime.now(tz=UTC).date().isoformat()}.csv"


def build_export_router(
    *,
    deps: ExportDependencies,
    config: ExportConfig,
) -> APIRouter:
    """Construct the FastAPI router for the export slice.

    Args:
        deps: Use-case callables and the admin-auth dependency.
        config: Per-deployment configuration (currently empty).

    Returns:
        A :class:`fastapi.APIRouter` with prefix ``/api/incidents``
        exposing the two export endpoints.
    """
    del config  # reserved for future use; consume to satisfy ARG
    router = APIRouter(prefix="/api/incidents", tags=["export"])

    @router.get("/export.csv")
    async def export_csv_endpoint(
        request: Request,
        actor_id: UserId = Depends(deps.require_admin),
    ) -> StreamingResponse:
        """GET handler — stream the full incident register as CSV."""
        client_ip = request.client.host if request.client else "unknown"
        generator = deps.export_register_csv(actor_id, client_ip)
        filename = _csv_filename()
        return StreamingResponse(
            generator,
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
            },
        )

    @router.get("/{public_id}/export-uodo-draft.pdf")
    async def export_uodo_pdf_endpoint(
        request: Request,
        public_id: str,
        actor_id: UserId = Depends(deps.require_admin),
    ) -> Response:
        """GET handler — render the per-incident UODO ZSI PDF draft."""
        public_id = _public_id_param(public_id)
        client_ip = request.client.host if request.client else "unknown"
        try:
            pdf_bytes = await deps.export_uodo_draft_pdf(public_id, actor_id, client_ip)
        except IncidentNotFound as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Incident not found",
            ) from exc
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="uodo-draft-{public_id}.pdf"',
            },
        )

    return router
