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

    ``export_rate_limit_per_minute`` becomes the slowapi limit string
    applied to both the CSV register dump and the per-incident UODO
    PDF endpoint. Production default is 30/minute (PRD spec.md); dev
    overrides to 300/minute so manual testing is not impeded.
    """

    export_rate_limit_per_minute: int = 30

    @property
    def export_rate_limit_string(self) -> str:
        """Return the slowapi limit string (``"<N>/minute"``)."""
        return f"{self.export_rate_limit_per_minute}/minute"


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
    limiter: Any | None = None,
) -> APIRouter:
    """Construct the FastAPI router for the export slice.

    Args:
        deps: Use-case callables and the admin-auth dependency.
        config: Per-deployment configuration carrying the rate-limit
            string consumed by ``limiter`` (when supplied).
        limiter: Optional ``slowapi.Limiter`` instance. When ``None``,
            no rate-limit decoration is applied — tests substitute a
            fake limiter or skip wiring it entirely.

    Returns:
        A :class:`fastapi.APIRouter` with prefix ``/api/incidents``
        exposing the two export endpoints.
    """
    router = APIRouter(prefix="/api/incidents", tags=["export"])

    async def export_csv_endpoint(
        request: Request,  # used by slowapi decorator when wired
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

    async def export_uodo_pdf_endpoint(
        request: Request,  # used by slowapi decorator when wired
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

    # chore-quality-pass P1.9 / design.md D6 — slowapi limit applied to both
    # endpoints. Same per-IP bucket because slowapi keys on the remote
    # address by default; the spec mandates CSV + PDF share the bucket.
    if limiter is not None:
        export_csv_endpoint = limiter.limit(config.export_rate_limit_string)(export_csv_endpoint)
        export_uodo_pdf_endpoint = limiter.limit(config.export_rate_limit_string)(
            export_uodo_pdf_endpoint
        )

    router.add_api_route(
        "/export.csv",
        export_csv_endpoint,
        methods=["GET"],
    )
    router.add_api_route(
        "/{public_id}/export-uodo-draft.pdf",
        export_uodo_pdf_endpoint,
        methods=["GET"],
    )

    return router
