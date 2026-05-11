"""Wire the export slice into the FastAPI app.

The export slice declares two narrow driven Protocols — :class:`IncidentReader`
and :class:`IncidentLister` — and leaves their implementations to the
composition root so the slice never imports from
``slices/incident_intake``. This module supplies both adapters by querying
``incident_table`` directly and materialising flat :class:`IncidentSnapshot`
value objects owned by the export slice.

The CSV path uses a :class:`fastapi.BackgroundTask` so the audit-event
commit happens *after* the streaming response body is fully sent — a client
that drops the connection mid-stream therefore never produces a successful
``EXPORT_CSV`` audit entry.
"""

from __future__ import annotations

import re
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import cast

from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.app.composition import AppContext
from naruszenia.app.dependencies import make_require_admin
from naruszenia.app.wiring._shared import UtcClock
from naruszenia.kernel.observability.sqlalchemy_audit_log import SqlalchemyAuditLog
from naruszenia.kernel.shared_kernel.types import Timestamp, UserId
from naruszenia.slices.export.adapters.driven.weasyprint_pdf_renderer import (
    WeasyprintPdfRenderer,
    make_template_environment,
)
from naruszenia.slices.export.adapters.driving.http import (
    ExportConfig,
    ExportDependencies,
    build_export_router,
)
from naruszenia.slices.export.application.use_cases.export_register_csv import (
    make_export_register_csv,
)
from naruszenia.slices.export.application.use_cases.export_uodo_draft_pdf import (
    make_export_uodo_draft_pdf,
)
from naruszenia.slices.export.domain.value_objects import IncidentSnapshot
from naruszenia.slices.incident_intake.adapters.driven.models import incident_table

__all__ = ["wire_export"]


_SPECIAL_DATA_CATEGORIES = frozenset(
    {
        "HEALTH",
        "GENETIC",
        "BIOMETRIC",
        "RACIAL_ETHNIC",
        "POLITICAL",
        "RELIGIOUS",
        "TRADE_UNION",
        "SEXUAL",
    }
)

_FIRST_INT_RE = re.compile(r"\d+")


def _date_to_timestamp(value: date | datetime | None) -> Timestamp | None:
    """Promote a SQL ``DATE`` to a UTC :class:`Timestamp` at midnight.

    ``DateTime`` values pass through unchanged. ``None`` returns ``None``.
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return cast(Timestamp, value if value.tzinfo else value.replace(tzinfo=UTC))
    return cast(Timestamp, datetime(value.year, value.month, value.day, tzinfo=UTC))


def _parse_persons_count(estimate: str | None) -> int | None:
    """Extract the first integer from a free-text estimate; ``None`` if absent.

    The intake form stores ``affected_persons_count_estimate`` as text
    (ranges like ``"100-500"``, free strings, or plain numbers). PRD-014's
    CSV column is numeric — we pick the first integer occurrence and drop
    anything we cannot parse.
    """
    if estimate is None:
        return None
    match = _FIRST_INT_RE.search(estimate)
    if match is None:
        return None
    return int(match.group(0))


def _snapshot_from_row(row: dict[str, object]) -> IncidentSnapshot:
    """Map one ``incident_table`` row dict to :class:`IncidentSnapshot`.

    Hand-mapped to keep the slice independent of intake's enum module.
    Multi-valued columns become tuples; dates are promoted to UTC
    timestamps; the free-text persons-count estimate is reduced to its
    first integer.
    """
    data_categories = tuple(cast(list[str], row["affected_data_categories"]))
    special = any(cat in _SPECIAL_DATA_CATEGORIES for cat in data_categories)
    report_date = cast(datetime, row["report_date"])
    if report_date.tzinfo is None:
        report_date = report_date.replace(tzinfo=UTC)
    return IncidentSnapshot(
        public_id=cast(str, row["public_id"]),
        status=cast(str, row["status"]),
        report_type=cast(str, row["report_type"]),
        report_date=cast(Timestamp, report_date),
        incident_occurred_date=_date_to_timestamp(cast(date | None, row["incident_occurred_date"])),
        discovery_date=_date_to_timestamp(cast(date | None, row["incident_detected_date"])),
        reporter_email=cast(str | None, row["reporter_email"]),
        affected_persons_count=_parse_persons_count(
            cast(str | None, row["affected_persons_count_estimate"])
        ),
        person_categories=tuple(cast(list[str], row["affected_person_categories"])),
        data_categories=data_categories,
        special_categories=special,
        breach_type=tuple(cast(list[str], row["breach_type"])),
        breach_cause=cast(str, row["breach_cause"]),
        breach_cause_detail=cast(str | None, row["breach_cause_detail"]),
        description=cast(str, row["incident_description"]),
        risk_level=cast(str, row["risk_level"]),
        risk_justification=cast(str, row["risk_justification"]),
        potential_consequences=tuple(cast(list[str], row["potential_consequences"])),
        remedial_actions_taken=cast(str | None, row["containment_measures"]),
        remedial_actions_planned=cast(str | None, row["remediation_measures"]),
        supervisory_authority_notified=cast(bool, row["supervisory_authority_notified"]),
        data_subjects_notified=cast(bool, row["subjects_notified"]),
    )


@dataclass(frozen=True)
class SessionIncidentReader:
    """``IncidentReader`` adapter that reads one row from ``incident_table``.

    Returns ``None`` when the ``public_id`` does not exist — the use case
    raises :class:`IncidentNotFound` which the HTTP layer maps to 404.
    """

    session: AsyncSession

    async def read(self, public_id: str) -> IncidentSnapshot | None:
        """Return a :class:`IncidentSnapshot` for ``public_id`` or ``None``."""
        stmt = select(incident_table).where(incident_table.c.public_id == public_id)
        result = await self.session.execute(stmt)
        row = result.mappings().first()
        if row is None:
            return None
        return _snapshot_from_row(dict(row))


@dataclass(frozen=True)
class SessionIncidentLister:
    """``IncidentLister`` adapter that streams every row.

    Uses ``stream_results=True`` + ``yield_per(100)`` so the full register
    never lives in memory simultaneously.
    """

    session: AsyncSession

    async def list_all(self) -> AsyncIterator[IncidentSnapshot]:
        """Yield one :class:`IncidentSnapshot` per row in ``incident_table``."""
        stmt = (
            select(incident_table)
            .order_by(incident_table.c.report_date.asc())
            .execution_options(stream_results=True, yield_per=100)
        )
        result = await self.session.stream(stmt)
        async for row in result.mappings():
            yield _snapshot_from_row(dict(row))


def wire_export(app: FastAPI, ctx: AppContext) -> None:
    """Mount the export router on ``app``.

    Builds per-request callables that open their own ``AsyncSession``:

    * ``export_csv`` returns an async iterator wrapped in a generator that
      commits the session after the final audit append.
    * ``export_pdf`` opens one session, performs the read + audit append,
      commits, and returns PDF bytes.
    """
    template_env = make_template_environment()
    renderer = WeasyprintPdfRenderer(template_env=template_env)
    clock = UtcClock()
    app_name = "Naruszeń app"
    controller_name = "Administrator danych"

    async def export_csv(actor_id: UserId, actor_ip: str) -> AsyncIterator[bytes]:
        """Stream the CSV register; commit the audit append at end-of-stream."""
        session = ctx.session_factory()
        try:
            audit_log = SqlalchemyAuditLog(session=session)
            incidents = SessionIncidentLister(session=session)
            real = make_export_register_csv(
                incidents=incidents,
                audit_log=audit_log,
                clock=clock,
            )
            try:
                async for chunk in real(actor_id, actor_ip):
                    yield chunk
                await session.commit()
            except Exception:
                await session.rollback()
                raise
        finally:
            await session.close()

    async def export_pdf(public_id: str, actor_id: UserId, actor_ip: str) -> bytes:
        """Render the UODO ZSI PDF for ``public_id`` and commit the audit event."""
        async with ctx.session_factory() as session:
            audit_log = SqlalchemyAuditLog(session=session)
            incidents = SessionIncidentReader(session=session)
            real = make_export_uodo_draft_pdf(
                incidents=incidents,
                renderer=renderer,
                audit_log=audit_log,
                clock=clock,
                app_name=app_name,
                controller_name=controller_name,
            )
            try:
                pdf_bytes = await real(public_id, actor_id, actor_ip)
            except Exception:
                await session.rollback()
                raise
            await session.commit()
            return pdf_bytes

    require_admin = make_require_admin(ctx.jwt_config)
    deps = ExportDependencies(
        export_register_csv=export_csv,
        export_uodo_draft_pdf=export_pdf,
        require_admin=require_admin,
    )
    # chore-quality-pass P1.9 — pass the slowapi limiter through so the
    # CSV + PDF endpoints share the per-IP bucket configured in Settings.
    export_config = ExportConfig(
        export_rate_limit_per_minute=ctx.settings.export_rate_limit_per_minute,
    )
    app.include_router(
        build_export_router(deps=deps, config=export_config, limiter=ctx.rate_limiter)
    )
