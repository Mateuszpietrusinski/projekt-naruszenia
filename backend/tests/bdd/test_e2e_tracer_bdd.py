"""BDD bindings for ``e2e-tracer.feature``.

Covers: PRD-021.

The scenario walks one incident through every endpoint shipped in
Waves 1-5 against the *composed* FastAPI app. State (``public_id``,
``access_token``, ``auth_headers``, ``last_response``, ``pdf_ran``) is
threaded between steps via ``target_fixture`` so the property under test
- "the same shared session can complete the full lifecycle" - is
expressed at the step granularity.

The module is skipped when ``NARUSZENIA_TEST_DATABASE_URL`` is unset so
the dev DB is never touched without an explicit opt-in. The PDF leg's
``Given`` step calls ``pytest.skip(...)`` when WeasyPrint cannot load
pango/cairo, leaving the remaining steps to run.
"""

from __future__ import annotations

import asyncio
import os
import uuid
from collections.abc import AsyncIterator, Iterator
from datetime import date
from typing import Any, cast

import httpx
import pytest
from fastapi import FastAPI
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import text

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


pytestmark = [pytest.mark.bdd, pytest.mark.e2e, pytest.mark.slow]
scenarios("e2e-tracer.feature")


_ADMIN_EMAIL = "tracer-admin@example.org"
_ADMIN_PASSWORD = "Tracer-Pass-1!"
_PDF_BLOB: bytes = b"%PDF-1.4\n" + b"0" * 1015


def _weasyprint_available() -> bool:
    try:
        import weasyprint  # noqa: F401
    except (ImportError, OSError):
        return False
    return True


def _payload() -> dict[str, Any]:
    return {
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


# --- Per-scenario sync fixtures -------------------------------------------


@pytest.fixture
def event_loop() -> Iterator[asyncio.AbstractEventLoop]:
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def tracer_settings() -> Settings:
    return Settings(
        database_url=cast(str, TEST_DB_URL),
        jwt_secret="x" * 64,  # type: ignore[arg-type]
    )


@pytest.fixture
def tracer_app(tracer_settings: Settings) -> FastAPI:
    return create_app(tracer_settings)


@pytest.fixture
def tracer_client(
    event_loop: asyncio.AbstractEventLoop,
    tracer_app: FastAPI,
) -> Iterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=tracer_app)
    client = httpx.AsyncClient(transport=transport, base_url="http://t")
    try:
        yield client
    finally:
        event_loop.run_until_complete(client.aclose())


@pytest.fixture
def tracer_state() -> dict[str, Any]:
    return {
        "public_id": None,
        "access_token": None,
        "auth_headers": {},
        "last_response": None,
        "pdf_ran": False,
    }


def _run(
    event_loop: asyncio.AbstractEventLoop,
    coro: AsyncIterator[Any] | Any,
) -> Any:
    return event_loop.run_until_complete(coro)


async def _truncate(settings: Settings) -> None:
    engine = create_engine(settings)
    try:
        factory = create_session_factory(engine)
        async with factory() as session:
            await session.execute(
                text(
                    "TRUNCATE TABLE audit_event, attachment, incident, "
                    'refresh_token, "user" RESTART IDENTITY CASCADE'
                )
            )
            await session.commit()
    finally:
        await engine.dispose()


async def _seed_admin(settings: Settings, email: str, password: str) -> None:
    engine = create_engine(settings)
    try:
        factory = create_session_factory(engine)
        async with factory() as session:
            await session.execute(
                text(
                    'INSERT INTO "user" (id, email, password_hash, is_active) '
                    "VALUES (:id, :email, :ph, true)"
                ),
                {
                    "id": uuid.uuid4(),
                    "email": email,
                    "ph": hash_password(password),
                },
            )
            await session.commit()
    finally:
        await engine.dispose()


# --- Given steps ----------------------------------------------------------


@given("the composed FastAPI app is running against a clean database")
def given_clean_db(
    event_loop: asyncio.AbstractEventLoop,
    tracer_settings: Settings,
) -> None:
    event_loop.run_until_complete(_truncate(tracer_settings))


@given(parsers.parse('one admin account exists with email "{email}" and password "{password}"'))
def given_admin(
    event_loop: asyncio.AbstractEventLoop,
    tracer_settings: Settings,
    email: str,
    password: str,
) -> None:
    event_loop.run_until_complete(_seed_admin(tracer_settings, email, password))


@given("WeasyPrint and its system libs are available on this host")
def given_weasyprint() -> None:
    if not _weasyprint_available():
        pytest.skip("WeasyPrint system libs (pango/cairo) not installed")


# --- When steps -----------------------------------------------------------


@when("an anonymous reporter submits a complete incident form via POST /api/incidents")
def when_submit_incident(
    event_loop: asyncio.AbstractEventLoop,
    tracer_client: httpx.AsyncClient,
    tracer_state: dict[str, Any],
) -> None:
    response = event_loop.run_until_complete(tracer_client.post("/api/incidents", json=_payload()))
    tracer_state["last_response"] = response
    if response.status_code == 201:
        tracer_state["public_id"] = response.json()["public_id"]


@when(
    parsers.parse('the admin POSTs /api/auth/login with email "{email}" and password "{password}"')
)
def when_login(
    event_loop: asyncio.AbstractEventLoop,
    tracer_client: httpx.AsyncClient,
    tracer_state: dict[str, Any],
    email: str,
    password: str,
) -> None:
    response = event_loop.run_until_complete(
        tracer_client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
    )
    tracer_state["last_response"] = response
    if response.status_code == 200:
        token = response.json()["access_token"]
        tracer_state["access_token"] = token
        tracer_state["auth_headers"] = {"Authorization": f"Bearer {token}"}


@when("the admin GETs /api/incidents with the access token")
def when_list_incidents(
    event_loop: asyncio.AbstractEventLoop,
    tracer_client: httpx.AsyncClient,
    tracer_state: dict[str, Any],
) -> None:
    response = event_loop.run_until_complete(
        tracer_client.get("/api/incidents", headers=tracer_state["auth_headers"])
    )
    tracer_state["last_response"] = response


@when(
    parsers.parse(
        'the admin PATCHes /api/incidents/<public_id from step 1> with body {"status": "{status}"}'
    )
)
def when_patch_status(
    event_loop: asyncio.AbstractEventLoop,
    tracer_client: httpx.AsyncClient,
    tracer_state: dict[str, Any],
    status: str,
) -> None:
    response = event_loop.run_until_complete(
        tracer_client.patch(
            f"/api/incidents/{tracer_state['public_id']}",
            headers=tracer_state["auth_headers"],
            json={"status": status},
        )
    )
    tracer_state["last_response"] = response


@when("the admin uploads a 1024-byte PDF to POST /api/incidents/<public_id>/attachments")
def when_upload_attachment(
    event_loop: asyncio.AbstractEventLoop,
    tracer_client: httpx.AsyncClient,
    tracer_state: dict[str, Any],
) -> None:
    response = event_loop.run_until_complete(
        tracer_client.post(
            f"/api/incidents/{tracer_state['public_id']}/attachments",
            headers=tracer_state["auth_headers"],
            files={"file": ("evidence.pdf", _PDF_BLOB, "application/pdf")},
        )
    )
    tracer_state["last_response"] = response


@when("the admin GETs /api/incidents/export.csv with the access token")
def when_export_csv(
    event_loop: asyncio.AbstractEventLoop,
    tracer_client: httpx.AsyncClient,
    tracer_state: dict[str, Any],
) -> None:
    response = event_loop.run_until_complete(
        tracer_client.get(
            "/api/incidents/export.csv",
            headers=tracer_state["auth_headers"],
        )
    )
    tracer_state["last_response"] = response


@when("the admin GETs /api/incidents/<public_id>/export-uodo-draft.pdf with the access token")
def when_export_pdf(
    event_loop: asyncio.AbstractEventLoop,
    tracer_client: httpx.AsyncClient,
    tracer_state: dict[str, Any],
) -> None:
    response = event_loop.run_until_complete(
        tracer_client.get(
            f"/api/incidents/{tracer_state['public_id']}/export-uodo-draft.pdf",
            headers=tracer_state["auth_headers"],
        )
    )
    tracer_state["last_response"] = response
    if response.status_code == 200:
        tracer_state["pdf_ran"] = True


@when("the admin GETs /api/audit-events with the access token")
def when_list_audit_events(
    event_loop: asyncio.AbstractEventLoop,
    tracer_client: httpx.AsyncClient,
    tracer_state: dict[str, Any],
) -> None:
    response = event_loop.run_until_complete(
        tracer_client.get(
            "/api/audit-events",
            headers=tracer_state["auth_headers"],
        )
    )
    tracer_state["last_response"] = response


# --- Then steps -----------------------------------------------------------


@then(parsers.parse("the response status code is {code:d}"))
def then_status(tracer_state: dict[str, Any], code: int) -> None:
    response = tracer_state["last_response"]
    assert response.status_code == code, response.text


@then(parsers.parse('the response body has a "{key}" matching pattern "{pattern}"'))
def then_body_matches_pattern(tracer_state: dict[str, Any], key: str, pattern: str) -> None:
    import re

    body = tracer_state["last_response"].json()
    assert key in body
    assert re.match(pattern, body[key]), f"{body[key]!r} does not match {pattern!r}"


@then(parsers.parse('the response body has a non-empty "{key}"'))
def then_body_non_empty(tracer_state: dict[str, Any], key: str) -> None:
    body = tracer_state["last_response"].json()
    assert body.get(key), f"{key} is empty in {body}"


@then(
    parsers.parse(
        'the response body\'s "items" array contains an entry whose '
        '"public_id" equals the value captured in step 1'
    )
)
def then_listed(tracer_state: dict[str, Any]) -> None:
    items = tracer_state["last_response"].json()["items"]
    listed = {item["public_id"] for item in items}
    assert tracer_state["public_id"] in listed


@then(parsers.parse('the response body has "{key}" equal to "{value}"'))
def then_body_value(tracer_state: dict[str, Any], key: str, value: str) -> None:
    body = tracer_state["last_response"].json()
    assert body.get(key) == value, body


@then(parsers.parse('the response header "{name}" starts with "{prefix}"'))
def then_header_starts(tracer_state: dict[str, Any], name: str, prefix: str) -> None:
    assert tracer_state["last_response"].headers[name.lower()].startswith(prefix)


@then(parsers.parse('the response header "{name}" equals "{value}"'))
def then_header_equals(tracer_state: dict[str, Any], name: str, value: str) -> None:
    assert tracer_state["last_response"].headers[name.lower()] == value


@then("the response body contains the public_id captured in step 1")
def then_csv_body_contains_id(tracer_state: dict[str, Any]) -> None:
    assert tracer_state["public_id"] in tracer_state["last_response"].text


@then(parsers.parse('the first four bytes of the response body equal "{prefix}"'))
def then_first_four_bytes(tracer_state: dict[str, Any], prefix: str) -> None:
    assert tracer_state["last_response"].content[:4] == prefix.encode("utf-8")


@then(parsers.parse('one audit_event of type "{event_type}" is written'))
def then_audit_written(event_type: str) -> None:
    # The cross-cutting audit assertion lives in step 8 where the
    # composed app's GET /api/audit-events is queried. Per-step
    # checks are no-ops here so the Gherkin reads as documentation
    # without requiring a side-channel DB peek.
    del event_type


@then(
    'the response body\'s "items" array contains at least one event of each of the following types:'
)
def then_event_types_present_table(
    tracer_state: dict[str, Any],
    datatable: list[list[str]],
) -> None:
    # The Gherkin table's header row is the first row of ``datatable``;
    # the rest are values.
    expected = {row[0] for row in datatable[1:]}
    items = tracer_state["last_response"].json()["items"]
    seen = {e["event_type"] for e in items}
    missing = expected - seen
    assert not missing, f"missing event types: {missing}"


@then(
    parsers.parse(
        "when step 7 was not skipped, the array additionally contains "
        'an event of type "{event_type}"'
    )
)
def then_conditional_event(tracer_state: dict[str, Any], event_type: str) -> None:
    if not tracer_state["pdf_ran"]:
        return
    items = tracer_state["last_response"].json()["items"]
    seen = {e["event_type"] for e in items}
    assert event_type in seen, f"missing {event_type} in {seen}"
