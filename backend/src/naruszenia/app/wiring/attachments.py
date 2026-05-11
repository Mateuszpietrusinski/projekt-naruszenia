"""Wire the attachments slice into the FastAPI app.

The attachments slice expects driving callables that satisfy
``UploadAttachment`` / ``ListAttachments`` / ``DownloadAttachment`` /
``HideAttachment``. Each opens a fresh ``AsyncSession`` so the per-request
unit of work covers repo writes + audit-log writes atomically.

The ``IncidentLookup`` Protocol is satisfied by :class:`SessionIncidentLookup`
from ``wiring/_shared.py`` so the attachments slice does not import from
incident_intake.
"""

from __future__ import annotations

from fastapi import FastAPI

from naruszenia.app.composition import AppContext
from naruszenia.app.dependencies import make_require_admin
from naruszenia.app.wiring._shared import SessionIncidentLookup, UtcClock
from naruszenia.kernel.observability.sqlalchemy_audit_log import SqlalchemyAuditLog
from naruszenia.kernel.shared_kernel.types import AttachmentId, UserId
from naruszenia.slices.attachments.adapters.driven.sqlalchemy_attachment_repository import (
    SqlalchemyAttachmentRepository,
)
from naruszenia.slices.attachments.adapters.driving.http import (
    AttachmentsConfig,
    AttachmentsDependencies,
    build_attachments_router,
)
from naruszenia.slices.attachments.application.ports.driving import DownloadResult
from naruszenia.slices.attachments.application.use_cases.download_attachment import (
    make_download_attachment,
)
from naruszenia.slices.attachments.application.use_cases.hide_attachment import (
    make_hide_attachment,
)
from naruszenia.slices.attachments.application.use_cases.list_attachments import (
    make_list_attachments,
)
from naruszenia.slices.attachments.application.use_cases.upload_attachment import (
    make_upload_attachment,
)
from naruszenia.slices.attachments.domain.exceptions import (
    AttachmentNotFound,
    FileTooLarge,
    IncidentNotFound,
    MimeNotAllowed,
    TooManyAttachments,
)
from naruszenia.slices.attachments.domain.value_objects import (
    AttachmentMetadata,
    UploadConstraints,
    UploadRequest,
)

__all__ = ["wire_attachments"]


_ALLOWED_MIMES = frozenset(
    {
        "application/pdf",
        "image/png",
        "image/jpeg",
        "text/plain",
        "text/csv",
    }
)


def wire_attachments(app: FastAPI, ctx: AppContext) -> None:
    """Mount the attachments router on ``app``.

    Each of the four driving callables opens its own session. Upload and Hide
    commit on success and on the expected ``IncidentNotFound`` /
    ``AttachmentNotFound`` paths so any audit events written are persisted.
    """
    constraints = UploadConstraints(
        max_size_bytes=ctx.settings.max_attachment_size_mb * 1024 * 1024,
        allowed_mimes=_ALLOWED_MIMES,
    )
    clock = UtcClock()

    async def upload(request: UploadRequest) -> AttachmentMetadata:
        async with ctx.session_factory() as session:
            repo = SqlalchemyAttachmentRepository(session=session)
            incidents = SessionIncidentLookup(session=session)
            audit_log = SqlalchemyAuditLog(session=session)
            real = make_upload_attachment(
                repo=repo,
                storage=ctx.file_storage,
                mime_validator=ctx.mime_validator,
                audit_log=audit_log,
                clock=clock,
                incidents=incidents,
                constraints=constraints,
            )
            try:
                result = await real(request)
            except (
                IncidentNotFound,
                FileTooLarge,
                MimeNotAllowed,
                TooManyAttachments,
            ):
                await session.rollback()
                raise
            except Exception:
                await session.rollback()
                raise
            await session.commit()
            return result

    async def list_(
        incident_public_id: str, *, include_hidden: bool = False
    ) -> list[AttachmentMetadata]:
        async with ctx.session_factory() as session:
            try:
                repo = SqlalchemyAttachmentRepository(session=session)
                incidents = SessionIncidentLookup(session=session)
                real = make_list_attachments(repo=repo, incidents=incidents)
                return await real(incident_public_id, include_hidden=include_hidden)
            finally:
                await session.rollback()

    async def download(
        incident_public_id: str,
        attachment_id: AttachmentId,
        actor_id: UserId,
        actor_ip: str,
    ) -> DownloadResult:
        async with ctx.session_factory() as session:
            repo = SqlalchemyAttachmentRepository(session=session)
            incidents = SessionIncidentLookup(session=session)
            audit_log = SqlalchemyAuditLog(session=session)
            real = make_download_attachment(
                repo=repo,
                storage=ctx.file_storage,
                audit_log=audit_log,
                incidents=incidents,
            )
            try:
                result = await real(
                    incident_public_id,
                    attachment_id,
                    actor_id,
                    actor_ip,
                )
            except (IncidentNotFound, AttachmentNotFound):
                await session.rollback()
                raise
            except Exception:
                await session.rollback()
                raise
            await session.commit()
            return result

    async def hide(
        incident_public_id: str,
        attachment_id: AttachmentId,
        is_hidden: bool,
        actor_id: UserId,
        actor_ip: str,
    ) -> AttachmentMetadata:
        async with ctx.session_factory() as session:
            repo = SqlalchemyAttachmentRepository(session=session)
            incidents = SessionIncidentLookup(session=session)
            audit_log = SqlalchemyAuditLog(session=session)
            real = make_hide_attachment(
                repo=repo,
                audit_log=audit_log,
                incidents=incidents,
            )
            try:
                result = await real(
                    incident_public_id,
                    attachment_id,
                    is_hidden,
                    actor_id,
                    actor_ip,
                )
            except (IncidentNotFound, AttachmentNotFound):
                await session.rollback()
                raise
            except Exception:
                await session.rollback()
                raise
            await session.commit()
            return result

    require_admin = make_require_admin(ctx.jwt_config)
    deps = AttachmentsDependencies(
        upload=upload,
        list_=list_,
        download=download,
        hide=hide,
        require_admin=require_admin,
    )
    config = AttachmentsConfig()
    app.include_router(build_attachments_router(deps=deps, config=config, limiter=ctx.rate_limiter))
