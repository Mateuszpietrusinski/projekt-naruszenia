"""End-to-end smoke flow against the composed FastAPI app.

Covers: PRD-021.

Drives one incident through every endpoint shipped in Waves 1-5 inside a
single HTTP session: public intake -> admin login -> admin list ->
status change -> attachment upload -> CSV export -> (conditional) PDF
export -> audit-trail verification. The point of this test is the
*integration property* that per-slice acceptance tests cannot prove:
the same SQLAlchemy session, JWT verifier, audit middleware, and FastAPI
router stack cooperate end-to-end under one composed app.

Requires a real Postgres test database. The module-level skip below
short-circuits the suite when ``NARUSZENIA_TEST_DATABASE_URL`` is not
set so the dev DB is never touched without an explicit opt-in.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import AsyncIterator
from datetime import date
from typing import Any, cast

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from naruszenia.app.main import create_app
from naruszenia.kernel.identity.config import Settings
from naruszenia.kernel.persistence.engine import create_engine, create_session_factory
from naruszenia.kernel.security.passwords import hash_password

TEST_DB_URL = os.environ.get("NARUSZENIA_TEST_DATABASE_URL")
if not TEST_DB_URL:
    pytest.skip(
        "set NARUSZENIA_TEST_DATABASE_URL to enable the e2e tracer "
        "(requires an alembic-migrated Postgres test DB)",
        allow_module_level=True,
    )


pytestmark = [pytest.mark.acceptance, pytest.mark.e2e, pytest.mark.slow]


def _weasyprint_available() -> bool:
    try:
        import weasyprint  # noqa: F401
    except (ImportError, OSError):
        return False
    return True


def _payload(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "report_type": "COMPLETE",
        "reporter_anonymous": True,
        "reporter_first_name": None,
        "reporter_last_name": None,
        "reporter_email": None,
        "reporter_phone": None,
        "reporter_role": None,
        "org_name": "Acme Sp. z o.o.",
        "org_regon": "012345678",
        "org_nip": "1234567890",
        "org_address": "ul. Testowa 1",
        "org_has_dpo": True,
        "dpo_name": "Jan Inspektor",
        "dpo_email": "iod@example.com",
        "dpo_phone": "+48123456789",
        "controller_contact_name": None,
        "controller_contact_email": None,
        "incident_occurred_date": str(date(2026, 5, 8)),
        "incident_occurred_time": "10:30",
        "incident_detected_date": str(date(2026, 5, 9)),
        "incident_detected_time": "11:00",
        "incident_location_system": "CRM database server",
        "incident_summary": "Unauthorized access to customer records",
        "incident_description": "An actor obtained read access via a misconfigured backup endpoint.",
        "incident_detection_source": "INTERNAL_AUDIT",
        "notification_delay_reason": None,
        "breach_type": ["CONFIDENTIALITY"],
        "breach_cause": "HUMAN_ERROR",
        "breach_cause_detail": None,
        "malicious_intent": False,
        "affected_person_categories": ["CUSTOMERS"],
        "affected_data_categories": ["CONTACT"],
        "special_categories_art9": False,
        "affected_persons_count_estimate": "120",
        "affected_records_count_estimate": "150",
        "children_involved": False,
        "data_encrypted": False,
        "data_pseudonymised": False,
        "risk_justification": "Contact data of ~120 customers; under 24h exposure window.",
        "potential_consequences": ["REPUTATIONAL_DAMAGE"],
        "consequences_description": "Possible spam targeting; no immediate financial risk.",
        "subjects_notified": True,
        "subjects_notification_reason": None,
        "containment_measures": "Backup endpoint reconfigured and access tokens rotated.",
        "remediation_measures": None,
        "communication_with_subjects": None,
        "supervisory_authority_notified": False,
        "supervisory_notification_date": None,
        "consent_data_processing": True,
        "declaration_truthfulness": True,
    }
    body.update(overrides)
    return body


# 1 KB blob that satisfies the magic-bytes sniff for PDF.
_PDF_BLOB: bytes = b"%PDF-1.4\n" + b"0" * 1015
_ADMIN_EMAIL = "tracer-admin@example.org"
_ADMIN_PASSWORD = "Tracer-Pass-1!"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        database_url=cast(str, TEST_DB_URL),
        jwt_secret="x" * 64,  # type: ignore[arg-type]
    )


@pytest_asyncio.fixture
async def engine_and_session(
    settings: Settings,
) -> AsyncIterator[tuple[AsyncEngine, async_sessionmaker[Any]]]:
    engine = create_engine(settings)
    factory = create_session_factory(engine)
    try:
        yield engine, factory
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def clean_db(
    engine_and_session: tuple[AsyncEngine, async_sessionmaker[Any]],
) -> AsyncIterator[None]:
    _engine, factory = engine_and_session
    async with factory() as session:
        # CASCADE handles FK chains: audit_event.incident_id -> incident,
        # attachment.incident_id -> incident, refresh_token.user_id -> user.
        # The "user" table name is a Postgres reserved word and must be
        # double-quoted.
        await session.execute(
            text(
                "TRUNCATE TABLE audit_event, attachment, incident, "
                'refresh_token, "user" RESTART IDENTITY CASCADE'
            )
        )
        await session.commit()
    yield


@pytest_asyncio.fixture
async def seeded_admin(
    clean_db: None,
    engine_and_session: tuple[AsyncEngine, async_sessionmaker[Any]],
) -> dict[str, Any]:
    _engine, factory = engine_and_session
    user_id = uuid.uuid4()
    async with factory() as session:
        await session.execute(
            text(
                'INSERT INTO "user" (id, email, password_hash, is_active) '
                "VALUES (:id, :email, :ph, true)"
            ),
            {
                "id": user_id,
                "email": _ADMIN_EMAIL,
                "ph": hash_password(_ADMIN_PASSWORD),
            },
        )
        await session.commit()
    return {"email": _ADMIN_EMAIL, "password": _ADMIN_PASSWORD, "user_id": str(user_id)}


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    return cast(FastAPI, create_app(settings))


@pytest_asyncio.fixture
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
        yield c


async def test_full_lifecycle_happy_path(
    client: httpx.AsyncClient,
    seeded_admin: dict[str, Any],
) -> None:
    # Step 1 - public intake (anonymous, no auth)
    intake_response = await client.post("/api/incidents", json=_payload())
    assert intake_response.status_code == 201, intake_response.text
    public_id = intake_response.json()["public_id"]
    assert public_id.startswith("AHE-")

    # Step 2 - admin login
    login_response = await client.post(
        "/api/auth/login",
        json={"email": seeded_admin["email"], "password": seeded_admin["password"]},
    )
    assert login_response.status_code == 200, login_response.text
    access_token = login_response.json()["access_token"]
    assert access_token
    auth_headers: dict[str, str] = {"Authorization": f"Bearer {access_token}"}

    # Step 3 - admin list
    list_response = await client.get("/api/incidents", headers=auth_headers)
    assert list_response.status_code == 200, list_response.text
    listed_ids = {item["public_id"] for item in list_response.json()["items"]}
    assert public_id in listed_ids

    # Step 4 - status change
    patch_response = await client.patch(
        f"/api/incidents/{public_id}",
        headers=auth_headers,
        json={"status": "IN_REVIEW"},
    )
    assert patch_response.status_code == 200, patch_response.text
    assert patch_response.json()["status"] == "IN_REVIEW"

    # Step 5 - attachment upload
    upload_response = await client.post(
        f"/api/incidents/{public_id}/attachments",
        headers=auth_headers,
        files={"file": ("evidence.pdf", _PDF_BLOB, "application/pdf")},
    )
    assert upload_response.status_code == 201, upload_response.text
    attachment_id = upload_response.json()["id"]
    assert attachment_id

    # Step 6 - CSV register export
    csv_response = await client.get("/api/incidents/export.csv", headers=auth_headers)
    assert csv_response.status_code == 200, csv_response.text
    assert csv_response.headers["content-type"].startswith("text/csv")
    assert public_id in csv_response.text

    # Step 7 - PDF export (conditional on WeasyPrint system libs).
    # Wrapping in a try/except pytest.skip.Exception lets step 8 still run
    # when the PDF leg is skipped on hosts without pango/cairo.
    pdf_ran = False
    if _weasyprint_available():
        try:
            pdf_response = await client.get(
                f"/api/incidents/{public_id}/export-uodo-draft.pdf",
                headers=auth_headers,
            )
            assert pdf_response.status_code == 200, pdf_response.text
            assert pdf_response.headers["content-type"] == "application/pdf"
            assert pdf_response.content[:4] == b"%PDF"
            pdf_ran = True
        except pytest.skip.Exception:
            pdf_ran = False

    # Step 8 - audit trail
    events_response = await client.get("/api/audit-events", headers=auth_headers)
    assert events_response.status_code == 200, events_response.text
    event_types = {e["event_type"] for e in events_response.json()["items"]}
    expected = {
        "INCIDENT_CREATED",
        "ADMIN_LOGIN",
        "STATUS_CHANGED",
        "ATTACHMENT_UPLOADED",
        "EXPORT_CSV",
    }
    if pdf_ran:
        expected.add("EXPORT_PDF")
    assert expected.issubset(event_types), f"missing: {expected - event_types}"
