"""FastAPI router for the attachments slice.

Four endpoints, all admin-only:

* ``POST   /api/incidents/{public_id}/attachments``
* ``GET    /api/incidents/{public_id}/attachments``
* ``GET    /api/incidents/{public_id}/attachments/{attachment_id}/download``
* ``PATCH  /api/incidents/{public_id}/attachments/{attachment_id}``

The router is constructed by :func:`build_attachments_router` from
collaborators wired by the composition root. The router never reads
``Settings`` or environment variables itself.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, UploadFile, status
from fastapi.responses import StreamingResponse

from naruszenia.kernel.shared_kernel.types import AttachmentId, UserId
from naruszenia.slices.attachments.adapters.driving.schemas import (
    AttachmentMetadataResponse,
    HideAttachmentRequest,
)
from naruszenia.slices.attachments.application.ports.driving import (
    DownloadAttachment,
    HideAttachment,
    ListAttachments,
    UploadAttachment,
)
from naruszenia.slices.attachments.domain.exceptions import (
    AttachmentNotFound,
    FileTooLarge,
    IncidentNotFound,
    MimeNotAllowed,
    TooManyAttachments,
)
from naruszenia.slices.attachments.domain.value_objects import UploadRequest

__all__ = [
    "AttachmentsConfig",
    "AttachmentsDependencies",
    "build_attachments_router",
]


@dataclass(frozen=True)
class AttachmentsConfig:
    """Per-deployment configuration for the attachments router.

    ``upload_rate_limit_per_minute`` becomes the slowapi limit string for
    the upload endpoint. The list / download / hide endpoints rely on
    the global default limit.
    """

    upload_rate_limit_per_minute: int = 10

    @property
    def upload_rate_limit_string(self) -> str:
        """Return the slowapi limit string (``"<N>/minute"``)."""
        return f"{self.upload_rate_limit_per_minute}/minute"


@dataclass(frozen=True)
class AttachmentsDependencies:
    """Use-case callables + identity dependency wired by composition."""

    upload: UploadAttachment
    list_: ListAttachments
    download: DownloadAttachment
    hide: HideAttachment
    require_admin: Any
    """Callable returning ``UserId`` for the authenticated admin.

    Typed ``Any`` because FastAPI's ``Depends`` machinery accepts any
    callable; the composition root supplies a real verifier that decodes
    the JWT and yields the admin id.
    """


def _public_id_param(public_id: str) -> str:
    """Reject path-traversal characters in ``public_id`` early."""
    if "/" in public_id or ".." in public_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid_public_id")
    return public_id


def build_attachments_router(
    deps: AttachmentsDependencies,
    config: AttachmentsConfig,
    limiter: Any | None = None,
) -> APIRouter:
    """Construct the FastAPI router for the attachments slice.

    Args:
        deps: Use-case callables and the admin-auth dependency.
        config: Rate-limit configuration for the upload endpoint.
        limiter: Optional ``slowapi.Limiter``; when ``None`` no rate-
            limit decoration is applied (tests).

    Returns:
        Router with prefix ``/api/incidents`` covering the four
        attachment endpoints.
    """
    router = APIRouter(prefix="/api/incidents", tags=["attachments"])

    async def upload_endpoint(
        request: Request,
        public_id: str,
        file: UploadFile,
        actor_id: UserId = Depends(deps.require_admin),  # noqa: B008 — FastAPI idiom
    ) -> Response:
        """POST handler — store one uploaded file against the incident."""
        public_id = _public_id_param(public_id)
        file_bytes = await file.read()
        client_ip = request.client.host if request.client else "unknown"
        upload_request = UploadRequest(
            incident_public_id=public_id,
            file_bytes=file_bytes,
            filename_original=file.filename or "unnamed",
            mime_hint=file.content_type or "application/octet-stream",
            actor_id=actor_id,
            actor_ip=client_ip,
        )
        try:
            metadata = await deps.upload(upload_request)
        except IncidentNotFound as exc:
            raise HTTPException(status_code=404, detail="incident_not_found") from exc
        except FileTooLarge as exc:
            raise HTTPException(status_code=413, detail="file_too_large") from exc
        except MimeNotAllowed as exc:
            raise HTTPException(status_code=415, detail="mime_not_allowed") from exc
        except TooManyAttachments as exc:
            raise HTTPException(
                status_code=409, detail="maximum number of attachments reached"
            ) from exc

        return _metadata_response(metadata, status_code=201)

    if limiter is not None:
        upload_endpoint = limiter.limit(config.upload_rate_limit_string)(upload_endpoint)

    router.add_api_route(
        "/{public_id}/attachments",
        upload_endpoint,
        methods=["POST"],
        status_code=status.HTTP_201_CREATED,
    )

    @router.get("/{public_id}/attachments")
    async def list_endpoint(
        public_id: str,
        include_hidden: bool = False,
        _actor_id: UserId = Depends(deps.require_admin),  # noqa: B008
    ) -> list[AttachmentMetadataResponse]:
        """GET handler — list metadata; hidden filtered out unless requested."""
        public_id = _public_id_param(public_id)
        try:
            items = await deps.list_(public_id, include_hidden=include_hidden)
        except IncidentNotFound as exc:
            raise HTTPException(status_code=404, detail="incident_not_found") from exc
        return [_to_response_model(item) for item in items]

    @router.get("/{public_id}/attachments/{attachment_id}/download")
    async def download_endpoint(
        request: Request,
        public_id: str,
        attachment_id: UUID,
        actor_id: UserId = Depends(deps.require_admin),  # noqa: B008
    ) -> StreamingResponse:
        """GET handler — stream attachment bytes with Content-Disposition."""
        public_id = _public_id_param(public_id)
        client_ip = request.client.host if request.client else "unknown"
        try:
            result = await deps.download(
                public_id,
                AttachmentId(attachment_id),
                actor_id,
                client_ip,
            )
        except IncidentNotFound as exc:
            raise HTTPException(status_code=404, detail="incident_not_found") from exc
        except AttachmentNotFound as exc:
            raise HTTPException(status_code=404, detail="attachment_not_found") from exc

        safe_name = result.filename_original.replace('"', "")

        async def _body_iter() -> Any:
            yield result.bytes

        return StreamingResponse(
            _body_iter(),
            media_type=result.mime_type,
            headers={
                "Content-Disposition": f'attachment; filename="{safe_name}"',
            },
        )

    @router.patch("/{public_id}/attachments/{attachment_id}")
    async def hide_endpoint(
        request: Request,
        public_id: str,
        attachment_id: UUID,
        body: HideAttachmentRequest,
        actor_id: UserId = Depends(deps.require_admin),  # noqa: B008
    ) -> AttachmentMetadataResponse:
        """PATCH handler — flip ``is_hidden`` (PRD-036)."""
        public_id = _public_id_param(public_id)
        client_ip = request.client.host if request.client else "unknown"
        try:
            metadata = await deps.hide(
                public_id,
                AttachmentId(attachment_id),
                body.is_hidden,
                actor_id,
                client_ip,
            )
        except IncidentNotFound as exc:
            raise HTTPException(status_code=404, detail="incident_not_found") from exc
        except AttachmentNotFound as exc:
            raise HTTPException(status_code=404, detail="attachment_not_found") from exc
        return _to_response_model(metadata)

    return router


def _to_response_model(metadata: Any) -> AttachmentMetadataResponse:
    """Convert an :class:`AttachmentMetadata` to its Pydantic projection."""
    return AttachmentMetadataResponse(
        id=metadata.id,
        filename_original=metadata.filename_original,
        mime_type=metadata.mime_type,
        size_bytes=metadata.size_bytes,
        uploaded_by=metadata.uploaded_by,
        uploaded_at=metadata.uploaded_at,
        is_hidden=metadata.is_hidden,
    )


def _metadata_response(metadata: Any, *, status_code: int) -> Response:
    """Return a JSONResponse with the given status code holding the metadata."""
    payload = _to_response_model(metadata)
    return Response(
        content=payload.model_dump_json(),
        media_type="application/json",
        status_code=status_code,
    )
