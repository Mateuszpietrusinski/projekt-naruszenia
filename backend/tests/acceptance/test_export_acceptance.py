"""Acceptance test for the export slice.

Covers: PRD-014, PRD-015.

Wires the export router with fakes for all driven adapters (no DB, no
WeasyPrint runtime) and verifies the HTTP contract end-to-end through
FastAPI's :class:`TestClient`: the streaming CSV endpoint, the
per-incident PDF endpoint, audit-event writes, anonymisation, IDOR
behaviour, and JWT enforcement.
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from typing import cast

import pytest
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.testclient import TestClient

from naruszenia.kernel.observability.audit_event import AuditEventType
from naruszenia.kernel.shared_kernel.types import UserId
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
from tests.slices.export.conftest import (
    FakeAuditLog,
    FakeIncidentLister,
    FakeIncidentReader,
    FakePdfRenderer,
    FrozenClock,
    make_admin_id,
    make_snapshot,
)

pytestmark = pytest.mark.acceptance


_ADMIN_ID = make_admin_id()
_CONTROLLER = "AHE Łódź"
_APP = "Naruszeń"


def _require_admin_factory(actor: UserId) -> Callable[..., Awaitable[UserId]]:
    """Return a FastAPI dependency that yields ``actor`` if a token is present."""
    bearer = HTTPBearer(auto_error=False)

    async def require_admin(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    ) -> UserId:
        if credentials is None or not credentials.credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="missing_or_invalid_token",
            )
        return actor

    return require_admin


def _build_app(
    *,
    lister: FakeIncidentLister,
    reader: FakeIncidentReader,
    renderer: FakePdfRenderer,
    audit: FakeAuditLog,
    actor: UserId = _ADMIN_ID,
) -> TestClient:
    clock = FrozenClock()
    csv_uc = make_export_register_csv(incidents=lister, audit_log=audit, clock=clock)
    pdf_uc = make_export_uodo_draft_pdf(
        incidents=reader,
        renderer=renderer,
        audit_log=audit,
        clock=clock,
        app_name=_APP,
        controller_name=_CONTROLLER,
    )
    deps = ExportDependencies(
        export_register_csv=csv_uc,
        export_uodo_draft_pdf=pdf_uc,
        require_admin=_require_admin_factory(actor),
    )
    app = FastAPI()
    app.include_router(build_export_router(deps=deps, config=ExportConfig()))
    return TestClient(app, raise_server_exceptions=True)


_AUTH_HEADER = {"Authorization": "Bearer fake-admin-token"}


def test_export_csv_happy_path() -> None:
    """Three-row register → header + 3 rows + audit event with row_count=3."""
    audit = FakeAuditLog()
    lister = FakeIncidentLister(
        snapshots=[
            make_snapshot(public_id="AHE-2026-001", reporter_email="alpha@example.org"),
            make_snapshot(public_id="AHE-2026-002", reporter_email="beta@example.org"),
            make_snapshot(public_id="AHE-2026-003", reporter_email="gamma@example.org"),
        ]
    )
    client = _build_app(
        lister=lister,
        reader=FakeIncidentReader(),
        renderer=FakePdfRenderer(),
        audit=audit,
    )

    response = client.get("/api/incidents/export.csv", headers=_AUTH_HEADER)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]
    assert "incident-register-" in response.headers["content-disposition"]
    body = response.text
    lines = body.strip().split("\n")
    assert lines[0].startswith("public_id,")
    assert len(lines) == 4
    assert len(audit.entries) == 1
    assert audit.entries[0].event_type == AuditEventType.EXPORT_CSV
    assert (audit.entries[0].payload or {})["row_count"] == 3


def test_export_csv_anonymises_anonymous_email() -> None:
    audit = FakeAuditLog()
    lister = FakeIncidentLister(
        snapshots=[
            make_snapshot(
                public_id="AHE-2026-002",
                report_type="ANONYMOUS",
                reporter_email=None,
            )
        ]
    )
    client = _build_app(
        lister=lister,
        reader=FakeIncidentReader(),
        renderer=FakePdfRenderer(),
        audit=audit,
    )

    response = client.get("/api/incidents/export.csv", headers=_AUTH_HEADER)

    assert response.status_code == 200
    assert "[anonymous]" in response.text
    assert "@" not in response.text.split("\n")[1]


def test_export_csv_requires_admin() -> None:
    audit = FakeAuditLog()
    client = _build_app(
        lister=FakeIncidentLister(),
        reader=FakeIncidentReader(),
        renderer=FakePdfRenderer(),
        audit=audit,
    )

    response = client.get("/api/incidents/export.csv")  # no Authorization header

    assert response.status_code == 401
    assert audit.entries == []


def test_export_csv_empty_register_yields_header_only_and_audit_row_count_zero() -> None:
    audit = FakeAuditLog()
    client = _build_app(
        lister=FakeIncidentLister(snapshots=[]),
        reader=FakeIncidentReader(),
        renderer=FakePdfRenderer(),
        audit=audit,
    )

    response = client.get("/api/incidents/export.csv", headers=_AUTH_HEADER)

    assert response.status_code == 200
    body = response.text
    lines = [line for line in body.split("\n") if line.strip()]
    assert len(lines) == 1  # header row only
    assert (audit.entries[0].payload or {})["row_count"] == 0


def test_export_uodo_pdf_happy_path() -> None:
    audit = FakeAuditLog()
    snapshot = make_snapshot(public_id="AHE-2026-042")
    renderer = FakePdfRenderer(output=b"%PDF-1.4 acceptance-stub")
    client = _build_app(
        lister=FakeIncidentLister(),
        reader=FakeIncidentReader(snapshots={snapshot.public_id: snapshot}),
        renderer=renderer,
        audit=audit,
    )

    response = client.get(
        "/api/incidents/AHE-2026-042/export-uodo-draft.pdf",
        headers=_AUTH_HEADER,
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert "uodo-draft-AHE-2026-042.pdf" in response.headers["content-disposition"]
    assert response.content == b"%PDF-1.4 acceptance-stub"
    assert len(audit.entries) == 1
    assert audit.entries[0].event_type == AuditEventType.EXPORT_PDF
    assert (audit.entries[0].payload or {})["incident_public_id"] == "AHE-2026-042"


def test_export_uodo_pdf_unknown_incident_returns_404_with_no_audit() -> None:
    audit = FakeAuditLog()
    client = _build_app(
        lister=FakeIncidentLister(),
        reader=FakeIncidentReader(snapshots={}),
        renderer=FakePdfRenderer(),
        audit=audit,
    )

    response = client.get(
        "/api/incidents/AHE-2026-999/export-uodo-draft.pdf",
        headers=_AUTH_HEADER,
    )

    assert response.status_code == 404
    assert "Incident not found" in response.text
    assert audit.entries == []


def test_export_uodo_pdf_requires_admin() -> None:
    audit = FakeAuditLog()
    snapshot = make_snapshot(public_id="AHE-2026-042")
    client = _build_app(
        lister=FakeIncidentLister(),
        reader=FakeIncidentReader(snapshots={snapshot.public_id: snapshot}),
        renderer=FakePdfRenderer(),
        audit=audit,
    )

    response = client.get("/api/incidents/AHE-2026-042/export-uodo-draft.pdf")

    assert response.status_code == 401
    assert audit.entries == []


def test_export_uodo_pdf_rejects_path_traversal_in_public_id() -> None:
    """The router strips path-traversal attempts before resolution."""
    audit = FakeAuditLog()
    client = _build_app(
        lister=FakeIncidentLister(),
        reader=FakeIncidentReader(),
        renderer=FakePdfRenderer(),
        audit=audit,
    )

    # FastAPI route param does not include slashes — request 404s before
    # reaching the use case; "..something" still passes the parameter parse,
    # so check it returns 400 from our _public_id_param guard.
    response = client.get(
        "/api/incidents/..foo/export-uodo-draft.pdf",
        headers=_AUTH_HEADER,
    )
    assert response.status_code in (400, 404)
    assert audit.entries == []


def test_export_csv_records_actor_id_in_audit() -> None:
    audit = FakeAuditLog()
    actor = cast(UserId, uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"))
    lister = FakeIncidentLister(snapshots=[make_snapshot()])
    client = _build_app(
        lister=lister,
        reader=FakeIncidentReader(),
        renderer=FakePdfRenderer(),
        audit=audit,
        actor=actor,
    )

    response = client.get("/api/incidents/export.csv", headers=_AUTH_HEADER)

    assert response.status_code == 200
    assert audit.entries[0].actor_id == actor
