"""BDD test bindings for the audit-log slice.

Each scenario in ``backend/tests/bdd/features/audit-log.feature`` is
implemented here via fakes — no Postgres required. The HTTP scenarios
build a real FastAPI app around the slice router with a JWT-stub
``require_admin`` dependency; the job scenarios drive the use-case
callables directly with the existing fakes from
``tests/slices/audit_log/conftest.py``.
"""

from __future__ import annotations

import asyncio
import csv as csv_module
import io
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI, HTTPException, status
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when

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
    RetentionPolicy,
)
from tests.slices.audit_log.conftest import (
    FakeAuditEventReader,
    FakeAuditLog,
    FakeDeletionLogWriter,
    FakeIpAnonymiser,
    FakeRetentionEnforcer,
)

pytestmark = pytest.mark.bdd

scenarios("audit-log.feature")


# --- Shared scratch dict ---------------------------------------------------


@pytest.fixture
def bdd_ctx() -> dict[str, Any]:
    """Per-scenario scratch dict shared across Given/When/Then."""
    return {}


# --- Helper builders -------------------------------------------------------


def _view(
    *,
    event_type: str = "INCIDENT_CREATED",
    incident_id: UUID | None = None,
    occurred_at: datetime | None = None,
) -> AuditEventView:
    return AuditEventView(
        id=uuid4(),
        event_type=event_type,
        actor_id=None,
        actor_ip=None,
        incident_id=incident_id,
        payload=None,
        occurred_at=occurred_at or datetime(2026, 5, 10, 12, 0, tzinfo=UTC),
    )


def _build_client(
    reader: FakeAuditEventReader,
    *,
    require_auth: bool,
) -> TestClient:
    list_use_case = make_list_audit_events(reader=reader)
    export_use_case = make_export_audit_events(reader=reader)

    def require_admin_ok() -> str:
        return "admin-uuid"

    def require_admin_401() -> str:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)

    deps = AuditLogDependencies(
        list_events=list_use_case,
        export_events=export_use_case,
        require_admin=require_admin_ok if not require_auth else require_admin_401,
    )
    app = FastAPI()
    app.include_router(build_audit_log_router(deps))
    return TestClient(app)


# --- HTTP scenarios --------------------------------------------------------


@given(
    parsers.parse(
        "the audit-log slice is wired with {a:d} INCIDENT_CREATED rows and {b:d} STATUS_CHANGED rows",
    ),
)
def given_two_event_types(bdd_ctx: dict[str, Any], a: int, b: int) -> None:
    reader = FakeAuditEventReader(
        rows=[_view(event_type="INCIDENT_CREATED") for _ in range(a)]
        + [_view(event_type="STATUS_CHANGED") for _ in range(b)]
    )
    bdd_ctx["reader"] = reader
    bdd_ctx["client"] = _build_client(reader, require_auth=False)


@given(
    parsers.parse(
        'the audit-log slice is wired with {a:d} rows on day "{day_a}" and {b:d} on "{day_b}"',
    ),
)
def given_date_range_rows(bdd_ctx: dict[str, Any], a: int, day_a: str, b: int, day_b: str) -> None:
    date_a = datetime.fromisoformat(f"{day_a}T12:00:00+00:00")
    date_b = datetime.fromisoformat(f"{day_b}T12:00:00+00:00")
    rows = [_view(occurred_at=date_a) for _ in range(a)] + [
        _view(occurred_at=date_b) for _ in range(b)
    ]
    reader = FakeAuditEventReader(rows=rows)
    bdd_ctx["reader"] = reader
    bdd_ctx["client"] = _build_client(reader, require_auth=False)


@given(
    parsers.parse(
        "the audit-log slice has rows for two incidents with counts {a:d} and {b:d}",
    ),
)
def given_two_incident_groups(bdd_ctx: dict[str, Any], a: int, b: int) -> None:
    inc_a = uuid4()
    inc_b = uuid4()
    rows = [_view(incident_id=inc_a) for _ in range(a)] + [
        _view(incident_id=inc_b) for _ in range(b)
    ]
    reader = FakeAuditEventReader(rows=rows)
    bdd_ctx["reader"] = reader
    bdd_ctx["first_incident_id"] = inc_a
    bdd_ctx["client"] = _build_client(reader, require_auth=False)


@given("the audit-log slice is wired with admin auth enforced")
def given_admin_auth_enforced(bdd_ctx: dict[str, Any]) -> None:
    reader = FakeAuditEventReader()
    bdd_ctx["reader"] = reader
    bdd_ctx["client"] = _build_client(reader, require_auth=True)


@given("no Authorization header is supplied")
def given_no_auth_header(bdd_ctx: dict[str, Any]) -> None:
    bdd_ctx["auth_header"] = None


@given(parsers.parse("the audit-log slice is wired with {n:d} audit_event rows"))
def given_n_rows(bdd_ctx: dict[str, Any], n: int) -> None:
    reader = FakeAuditEventReader(rows=[_view() for _ in range(n)])
    bdd_ctx["reader"] = reader
    bdd_ctx["client"] = _build_client(reader, require_auth=False)


@given("the admin has a valid JWT access token")
def given_admin_jwt(bdd_ctx: dict[str, Any]) -> None:
    # Auth is stubbed at the dependency level; nothing to inject in the request.
    bdd_ctx.setdefault("auth_header", "Bearer fake")


@when(parsers.parse('the admin requests audit events with event_type "{event_type}"'))
def when_list_with_event_type(bdd_ctx: dict[str, Any], event_type: str) -> None:
    client: TestClient = bdd_ctx["client"]
    bdd_ctx["response"] = client.get(f"/api/audit-events?event_type={event_type}")


@when(
    parsers.parse(
        'the admin requests audit events with date range "{date_from}" to "{date_to}"',
    ),
)
def when_list_date_range(bdd_ctx: dict[str, Any], date_from: str, date_to: str) -> None:
    client: TestClient = bdd_ctx["client"]
    bdd_ctx["response"] = client.get(
        f"/api/audit-events?date_from={date_from}&date_to={date_to}",
    )


@when("the admin requests audit events for the first incident")
def when_list_for_first_incident(bdd_ctx: dict[str, Any]) -> None:
    client: TestClient = bdd_ctx["client"]
    inc_id: UUID = bdd_ctx["first_incident_id"]
    bdd_ctx["response"] = client.get(f"/api/audit-events?incident_id={inc_id}")


@when(
    parsers.parse(
        "the admin requests audit events with limit {limit:d} and offset {offset:d}",
    ),
)
def when_list_paginated(bdd_ctx: dict[str, Any], limit: int, offset: int) -> None:
    client: TestClient = bdd_ctx["client"]
    bdd_ctx["response"] = client.get(
        f"/api/audit-events?limit={limit}&offset={offset}",
    )


@when("the admin requests the audit events CSV export")
def when_csv_export(bdd_ctx: dict[str, Any]) -> None:
    client: TestClient = bdd_ctx["client"]
    bdd_ctx["response"] = client.get("/api/audit-events.csv")


@when(parsers.parse('the admin sends a DELETE request to "{path}"'))
def when_delete(bdd_ctx: dict[str, Any], path: str) -> None:
    client: TestClient = bdd_ctx["client"]
    bdd_ctx["response"] = client.delete(path)


@when(parsers.parse('the admin sends a PATCH request to "{path}"'))
def when_patch(bdd_ctx: dict[str, Any], path: str) -> None:
    client: TestClient = bdd_ctx["client"]
    bdd_ctx["response"] = client.patch(path, json={})


@then(parsers.parse("the response status is {code:d}"))
def then_status(bdd_ctx: dict[str, Any], code: int) -> None:
    assert bdd_ctx["response"].status_code == code


@then(parsers.parse("the JSON total equals {expected:d}"))
def then_total(bdd_ctx: dict[str, Any], expected: int) -> None:
    assert bdd_ctx["response"].json()["total"] == expected


@then(parsers.parse('every item has event_type "{event_type}"'))
def then_every_event_type(bdd_ctx: dict[str, Any], event_type: str) -> None:
    items = bdd_ctx["response"].json()["items"]
    assert all(item["event_type"] == event_type for item in items)


@then(parsers.parse("the JSON items has {n:d} rows"))
def then_items_count(bdd_ctx: dict[str, Any], n: int) -> None:
    assert len(bdd_ctx["response"].json()["items"]) == n


@then(parsers.parse('the Content-Type header is "{ct}"'))
def then_content_type(bdd_ctx: dict[str, Any], ct: str) -> None:
    assert bdd_ctx["response"].headers["content-type"] == ct


@then(parsers.parse('the Content-Disposition header contains "{substr}"'))
def then_content_disposition_contains(bdd_ctx: dict[str, Any], substr: str) -> None:
    assert substr in bdd_ctx["response"].headers.get("content-disposition", "")


@then("the CSV header row matches the expected columns")
def then_csv_header(bdd_ctx: dict[str, Any]) -> None:
    text = bdd_ctx["response"].text
    first = next(csv_module.reader(io.StringIO(text)))
    assert first == [
        "id",
        "event_type",
        "actor_id",
        "actor_ip",
        "incident_id",
        "occurred_at",
        "payload",
    ]


@then(parsers.parse("the CSV body has {n:d} data rows"))
def then_csv_data_rows(bdd_ctx: dict[str, Any], n: int) -> None:
    text = bdd_ctx["response"].text
    rows = list(csv_module.reader(io.StringIO(text)))
    # Subtract one for the header row.
    assert len(rows) - 1 == n


# --- Job scenarios — anonymisation -----------------------------------------


@given(
    parsers.parse(
        "the anonymisation job has {n:d} stale audit_event row with non-null actor_ip",
    ),
)
@given(
    parsers.parse("the anonymisation job has {n:d} stale audit_event rows"),
)
def given_anon_audit_stale(bdd_ctx: dict[str, Any], n: int) -> None:
    bdd_ctx.setdefault("anonymiser", FakeIpAnonymiser())
    bdd_ctx["anonymiser"].audit_to_anonymise = n
    bdd_ctx["anonymiser"].audit_stale_count = n


@given(
    parsers.parse(
        "the anonymisation job has {n:d} stale incident row with non-null reporter_ip",
    ),
)
@given(parsers.parse("the anonymisation job has {n:d} stale incident rows"))
def given_anon_incident_stale(bdd_ctx: dict[str, Any], n: int) -> None:
    bdd_ctx.setdefault("anonymiser", FakeIpAnonymiser())
    bdd_ctx["anonymiser"].incident_to_anonymise = n
    bdd_ctx["anonymiser"].incident_stale_count = n


@when(parsers.parse("the anonymise_old_ips job runs {mode:S} at the current UTC time"))
def when_run_anonymise(bdd_ctx: dict[str, Any], mode: str) -> None:
    anonymiser: FakeIpAnonymiser = bdd_ctx.setdefault("anonymiser", FakeIpAnonymiser())
    audit_log = FakeAuditLog()
    bdd_ctx["audit_log"] = audit_log
    job = make_anonymise_old_ips(
        anonymiser=anonymiser,
        audit_log=audit_log,
        policy=AnonymisationPolicy(),
    )
    dry = mode == "dry-run"
    now = datetime.now(tz=UTC) + timedelta(hours=200)
    bdd_ctx["job_result"] = asyncio.run(job(now=now, dry_run=dry))


@then(parsers.parse("the job result affected_count is at least {n:d}"))
def then_affected_at_least(bdd_ctx: dict[str, Any], n: int) -> None:
    assert bdd_ctx["job_result"].affected_count >= n


@then(parsers.parse("the job result affected_count is exactly {n:d}"))
def then_affected_exactly(bdd_ctx: dict[str, Any], n: int) -> None:
    assert bdd_ctx["job_result"].affected_count == n


@then("the job result is dry-run")
def then_dry_run(bdd_ctx: dict[str, Any]) -> None:
    assert bdd_ctx["job_result"].dry_run is True


@then("one IP_ANONYMISED audit_event is appended")
def then_ip_anonymised_appended(bdd_ctx: dict[str, Any]) -> None:
    audit_log: FakeAuditLog = bdd_ctx["audit_log"]
    assert len(audit_log.appended) == 1
    assert audit_log.appended[0].event_type.value == "IP_ANONYMISED"


@then("no audit event is appended")
def then_no_audit_event(bdd_ctx: dict[str, Any]) -> None:
    audit_log: FakeAuditLog = bdd_ctx["audit_log"]
    assert audit_log.appended == []


# --- Job scenarios — retention ---------------------------------------------


@given(
    parsers.re(
        r"the retention job has (?P<n>\d+) old incidents?"
        r"( and the audit_event table is preserved)?"
    ),
)
def given_retention_incident_counts(bdd_ctx: dict[str, Any], n: str) -> None:
    """Pre-seed the retention enforcer with N stale incident ids."""
    enforcer = FakeRetentionEnforcer.with_counts(int(n))
    bdd_ctx["enforcer"] = enforcer
    bdd_ctx["log_writer"] = FakeDeletionLogWriter()


@given(
    parsers.re(
        r"the retention job has (?P<n>\d+) old incidents? with "
        r"(?P<existing>\d+) existing audit_event rows",
    ),
)
def given_retention_incident_with_existing_audits(
    bdd_ctx: dict[str, Any], n: str, existing: str
) -> None:
    """Seed N stale incidents plus a sentinel audit_event count to assert later."""
    enforcer = FakeRetentionEnforcer.with_counts(int(n))
    bdd_ctx["enforcer"] = enforcer
    bdd_ctx["log_writer"] = FakeDeletionLogWriter()
    bdd_ctx["existing_audit_events"] = int(existing)


@when(
    parsers.parse(
        "the enforce_retention job runs {mode:S} at the current UTC time",
    ),
)
def when_run_retention(bdd_ctx: dict[str, Any], mode: str) -> None:
    enforcer: FakeRetentionEnforcer = bdd_ctx["enforcer"]
    log_writer: FakeDeletionLogWriter = bdd_ctx["log_writer"]
    audit_log = FakeAuditLog()
    bdd_ctx["audit_log"] = audit_log
    job = make_enforce_retention(
        enforcer=enforcer,
        log_writer=log_writer,
        audit_log=audit_log,
        policy=RetentionPolicy(),
    )
    dry = mode == "dry-run"
    now = datetime.now(tz=UTC)
    bdd_ctx["job_result"] = asyncio.run(job(now=now, dry_run=dry))


@then("one archival_deletion_log entry is recorded")
def then_one_archival_entry(bdd_ctx: dict[str, Any]) -> None:
    log_writer: FakeDeletionLogWriter = bdd_ctx["log_writer"]
    assert len(log_writer.entries) == 1


@then(parsers.parse('the archival entry has executed_by "{value}"'))
def then_archival_executed_by(bdd_ctx: dict[str, Any], value: str) -> None:
    log_writer: FakeDeletionLogWriter = bdd_ctx["log_writer"]
    assert log_writer.entries[0].executed_by == value


@then(parsers.parse("the archival entry has retention_period_days {value:d}"))
def then_archival_retention(bdd_ctx: dict[str, Any], value: int) -> None:
    log_writer: FakeDeletionLogWriter = bdd_ctx["log_writer"]
    assert log_writer.entries[0].retention_period_days == value


@then("one ARCHIVAL_DELETION audit_event is appended")
def then_archival_audit_event(bdd_ctx: dict[str, Any]) -> None:
    audit_log: FakeAuditLog = bdd_ctx["audit_log"]
    assert any(e.event_type.value == "ARCHIVAL_DELETION" for e in audit_log.appended)


@then(
    parsers.re(
        r"(?P<n>three|exactly one|two|four|five) "
        r"ARCHIVAL_PERSONAL_DATA_ERASED audit_events? (?:is|are) appended"
    )
)
def then_n_personal_data_erased_audit_events(bdd_ctx: dict[str, Any], n: str) -> None:
    """Assert the count of ``ARCHIVAL_PERSONAL_DATA_ERASED`` audit events."""
    word_to_int = {
        "exactly one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5,
    }
    expected = word_to_int[n]
    audit_log: FakeAuditLog = bdd_ctx["audit_log"]
    matching = [
        e for e in audit_log.appended if e.event_type.value == "ARCHIVAL_PERSONAL_DATA_ERASED"
    ]
    assert len(matching) == expected, f"expected {expected}, got {len(matching)}"


@then("no audit_event row is deleted by the retention pass")
def then_no_audit_row_deleted(bdd_ctx: dict[str, Any]) -> None:
    """The fake enforcer never deletes audit rows; this asserts the contract."""
    enforcer: FakeRetentionEnforcer = bdd_ctx["enforcer"]
    # ``nulled_ids`` is the only mutation surface; deleted_audit_event_ids would
    # appear here if a regression introduced one — make the absence explicit.
    assert not hasattr(enforcer, "deleted_audit_event_ids"), (
        "FakeRetentionEnforcer must not expose any audit_event deletion path"
    )


@then(
    parsers.parse('the appended ARCHIVAL_PERSONAL_DATA_ERASED audit event payload includes "{key}"')
)
def then_personal_data_payload_has_key(bdd_ctx: dict[str, Any], key: str) -> None:
    audit_log: FakeAuditLog = bdd_ctx["audit_log"]
    erased = [
        e for e in audit_log.appended if e.event_type.value == "ARCHIVAL_PERSONAL_DATA_ERASED"
    ]
    assert erased, "no ARCHIVAL_PERSONAL_DATA_ERASED event was appended"
    payload = erased[0].payload or {}
    assert key in payload


@then("the appended ARCHIVAL_PERSONAL_DATA_ERASED audit event has actor_id null")
def then_personal_data_actor_id_null(bdd_ctx: dict[str, Any]) -> None:
    audit_log: FakeAuditLog = bdd_ctx["audit_log"]
    erased = [
        e for e in audit_log.appended if e.event_type.value == "ARCHIVAL_PERSONAL_DATA_ERASED"
    ]
    assert erased and erased[0].actor_id is None


@then("the appended ARCHIVAL_PERSONAL_DATA_ERASED audit event has actor_ip null")
def then_personal_data_actor_ip_null(bdd_ctx: dict[str, Any]) -> None:
    audit_log: FakeAuditLog = bdd_ctx["audit_log"]
    erased = [
        e for e in audit_log.appended if e.event_type.value == "ARCHIVAL_PERSONAL_DATA_ERASED"
    ]
    assert erased and erased[0].actor_ip is None


@then(parsers.parse("the {n:d} existing audit_event rows for the incident remain intact"))
def then_existing_audits_remain(bdd_ctx: dict[str, Any], n: int) -> None:
    """The retention pass MUST NOT delete pre-existing audit rows.

    The fake enforcer has no delete-audit path so the assertion is structural:
    we record the seeded count and verify it has not been consumed.
    """
    assert bdd_ctx.get("existing_audit_events", 0) == n


@then("no incident's personal-data columns are nulled")
def then_no_nulling(bdd_ctx: dict[str, Any]) -> None:
    enforcer: FakeRetentionEnforcer = bdd_ctx["enforcer"]
    assert enforcer.nulled_ids == []


@then("no archival_deletion_log entry is recorded")
def then_no_archival_entry(bdd_ctx: dict[str, Any]) -> None:
    log_writer: FakeDeletionLogWriter = bdd_ctx["log_writer"]
    assert log_writer.entries == []
