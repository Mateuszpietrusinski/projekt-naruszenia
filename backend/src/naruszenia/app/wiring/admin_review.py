"""Wire the admin-review slice into the FastAPI app.

The slice declares its own JWT verification via ``AdminReviewConfig``
(it builds ``_build_require_admin(config)`` internally from the shared
``JwtConfig``). This wiring therefore does NOT pass a require_admin dep —
only the four use cases (list / show / update / show_audit), each in a
session-per-request wrapper.
"""

from __future__ import annotations

from fastapi import FastAPI

from naruszenia.app.composition import AppContext
from naruszenia.kernel.observability.sqlalchemy_audit_log import SqlalchemyAuditLog
from naruszenia.slices.admin_review.adapters.driven.sqlalchemy_audit_event_reader import (
    SqlalchemyAuditEventReader,
)
from naruszenia.slices.admin_review.adapters.driven.sqlalchemy_incident_mutator import (
    SqlalchemyIncidentMutator,
)
from naruszenia.slices.admin_review.adapters.driven.sqlalchemy_incident_reader import (
    SqlalchemyIncidentReader,
)
from naruszenia.slices.admin_review.adapters.driving.http import (
    AdminReviewConfig,
    make_admin_review_router,
)
from naruszenia.slices.admin_review.application.use_cases.list_incidents import (
    make_list_incidents,
)
from naruszenia.slices.admin_review.application.use_cases.show_audit import (
    make_show_audit,
)
from naruszenia.slices.admin_review.application.use_cases.show_incident import (
    make_show_incident,
)
from naruszenia.slices.admin_review.application.use_cases.update_incident import (
    make_update_incident,
)
from naruszenia.slices.admin_review.domain.entities import (
    AuditEventSummary,
    IncidentDetail,
    IncidentSummary,
)
from naruszenia.slices.admin_review.domain.exceptions import (
    IncidentNotFound,
    IncidentVersionConflict,
    NoteTextTooLong,
    SupervisoryDateInFuture,
    SupervisoryDateRequired,
)
from naruszenia.slices.admin_review.domain.value_objects import (
    AdminId,
    ListFilter,
    Pagination,
)

__all__ = ["wire_admin_review"]


def wire_admin_review(app: FastAPI, ctx: AppContext) -> None:
    """Mount the admin-review router on ``app``.

    The four use-case wrappers each open their own ``AsyncSession``. The
    update use case commits on success and on the expected domain errors
    (so any audit events written along the way persist); reads roll back on
    error since they write no state.
    """

    async def list_incidents(
        filter: ListFilter, pagination: Pagination
    ) -> tuple[list[IncidentSummary], int]:
        async with ctx.session_factory() as session:
            try:
                reader = SqlalchemyIncidentReader(session=session)
                real = make_list_incidents(reader)
                return await real(filter=filter, pagination=pagination)
            finally:
                await session.rollback()

    async def show_incident(public_id: str) -> IncidentDetail:
        async with ctx.session_factory() as session:
            try:
                reader = SqlalchemyIncidentReader(session=session)
                audit_reader = SqlalchemyAuditEventReader(session=session)
                real = make_show_incident(reader, audit_reader)
                return await real(public_id)
            finally:
                await session.rollback()

    async def update_incident(
        public_id: str,
        note: object,
        actor: AdminId,
        actor_ip: str | None,
        expected_version: int | None = None,
    ) -> IncidentDetail:
        async with ctx.session_factory() as session:
            reader = SqlalchemyIncidentReader(session=session)
            mutator = SqlalchemyIncidentMutator(session=session)
            audit_reader = SqlalchemyAuditEventReader(session=session)
            audit_log = SqlalchemyAuditLog(session=session)
            real = make_update_incident(
                reader=reader,
                mutator=mutator,
                audit_reader=audit_reader,
                audit_log=audit_log,
            )
            try:
                result = await real(
                    public_id=public_id,
                    note=note,
                    actor=actor,
                    actor_ip=actor_ip,
                    expected_version=expected_version,
                )
            except (
                IncidentNotFound,
                IncidentVersionConflict,
                NoteTextTooLong,
                SupervisoryDateInFuture,
                SupervisoryDateRequired,
            ):
                await session.rollback()
                raise
            except Exception:
                await session.rollback()
                raise
            await session.commit()
            return result

    async def show_audit(public_id: str) -> list[AuditEventSummary]:
        async with ctx.session_factory() as session:
            try:
                reader = SqlalchemyIncidentReader(session=session)
                audit_reader = SqlalchemyAuditEventReader(session=session)
                real = make_show_audit(reader, audit_reader)
                return await real(public_id)
            finally:
                await session.rollback()

    router = make_admin_review_router(
        list_incidents=list_incidents,
        show_incident=show_incident,
        update_incident=update_incident,
        show_audit=show_audit,
        config=AdminReviewConfig(
            jwt_config=ctx.jwt_config,
            enforce_if_match=ctx.settings.enforce_if_match,
        ),
    )
    app.include_router(router)
