"""Wire the audit-log slice into the FastAPI app.

The HTTP router (``/api/audit-events`` JSON list + CSV) is mounted with
session-per-request wrappers. The scheduled jobs (``anonymise_old_ips`` and
``enforce_retention``) are attached to ``app.state.audit_jobs`` as plain
async callables that open their own session per invocation, ready for
external invocation by host cron / systemd / future APScheduler.

# TODO: scheduler — when APScheduler is added, register both callables in
# ``app.state.audit_jobs`` against ``AsyncIOScheduler.add_job(cron=...)``.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

from fastapi import FastAPI

from naruszenia.app.composition import AppContext
from naruszenia.app.dependencies import make_require_admin
from naruszenia.kernel.observability.sqlalchemy_audit_log import SqlalchemyAuditLog
from naruszenia.slices.audit_log.adapters.driven.sqlalchemy_audit_event_reader import (
    SqlalchemyAuditEventReader,
)
from naruszenia.slices.audit_log.adapters.driven.sqlalchemy_deletion_log_writer import (
    SqlalchemyDeletionLogWriter,
)
from naruszenia.slices.audit_log.adapters.driven.sqlalchemy_ip_anonymiser import (
    SqlalchemyIpAnonymiser,
)
from naruszenia.slices.audit_log.adapters.driven.sqlalchemy_retention_enforcer import (
    SqlalchemyRetentionEnforcer,
)
from naruszenia.slices.audit_log.adapters.driving.http import (
    AuditLogDependencies,
    build_audit_log_router,
)
from naruszenia.slices.audit_log.application.use_cases.anonymise_old_ips import (
    make_anonymise_old_ips,
)
from naruszenia.slices.audit_log.application.use_cases.enforce_retention import (
    make_enforce_retention,
)
from naruszenia.slices.audit_log.application.use_cases.export_audit_events import (
    make_export_audit_events,
)
from naruszenia.slices.audit_log.application.use_cases.list_audit_events import (
    make_list_audit_events,
)
from naruszenia.slices.audit_log.domain.projections import AuditEventView
from naruszenia.slices.audit_log.domain.value_objects import (
    AnonymisationPolicy,
    AuditFilter,
    JobResult,
    RetentionPolicy,
)

__all__ = ["wire_audit_log"]


def wire_audit_log(app: FastAPI, ctx: AppContext) -> None:
    """Mount the audit-log router on ``app`` and attach scheduled jobs.

    Builds session-per-request wrappers for the read endpoints and standalone
    job callables for the anonymise / retention schedules. The jobs accept a
    ``now: datetime`` and a ``dry_run: bool`` and run against a fresh session
    per invocation — safe for external cron without slice modification.
    """

    async def list_events(*, filter: AuditFilter) -> tuple[list[AuditEventView], int]:
        async with ctx.session_factory() as session:
            try:
                reader = SqlalchemyAuditEventReader(session=session)
                real = make_list_audit_events(reader=reader)
                return await real(filter=filter)
            finally:
                await session.rollback()

    async def export_events(*, filter: AuditFilter) -> bytes:
        async with ctx.session_factory() as session:
            try:
                reader = SqlalchemyAuditEventReader(session=session)
                real = make_export_audit_events(reader=reader)
                return await real(filter=filter)
            finally:
                await session.rollback()

    require_admin = make_require_admin(ctx.jwt_config)
    deps = AuditLogDependencies(
        list_events=list_events,
        export_events=export_events,
        require_admin=require_admin,
    )
    app.include_router(build_audit_log_router(deps))

    # --- scheduled-job callables, attached to app.state.audit_jobs ---------

    anon_policy = AnonymisationPolicy()
    retention_policy = RetentionPolicy()

    async def anonymise_job(*, now: datetime, dry_run: bool = False) -> JobResult:
        async with ctx.session_factory() as session:
            anonymiser = SqlalchemyIpAnonymiser(session=session)
            audit_log = SqlalchemyAuditLog(session=session)
            real = make_anonymise_old_ips(
                anonymiser=anonymiser,
                audit_log=audit_log,
                policy=anon_policy,
            )
            try:
                result = await real(now=now, dry_run=dry_run)
            except Exception:
                await session.rollback()
                raise
            await session.commit()
            return result

    async def retention_job(*, now: datetime, dry_run: bool = False) -> JobResult:
        async with ctx.session_factory() as session:
            enforcer = SqlalchemyRetentionEnforcer(session=session)
            log_writer = SqlalchemyDeletionLogWriter(session=session)
            audit_log = SqlalchemyAuditLog(session=session)
            real = make_enforce_retention(
                enforcer=enforcer,
                log_writer=log_writer,
                audit_log=audit_log,
                policy=retention_policy,
            )
            try:
                result = await real(now=now, dry_run=dry_run)
            except Exception:
                await session.rollback()
                raise
            await session.commit()
            return result

    audit_jobs: dict[str, Callable[..., Any]] = {
        "anonymise": anonymise_job,
        "retention": retention_job,
    }
    app.state.audit_jobs = audit_jobs
