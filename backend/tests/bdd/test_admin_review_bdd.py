"""BDD test binding for ``admin-review.feature``.

Step definitions live in this module per pytest-bdd 8 conventions. The
HTTP layer is exercised via ``fastapi.testclient.TestClient`` against a
``FastAPI`` app built per scenario with fake driven adapters; the JWT
verification path is the real kernel ``decode_access``.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from typing import Any

import jwt
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when

from naruszenia.kernel.observability.audit_event import AuditEntry, AuditLog
from naruszenia.kernel.security.tokens import JwtConfig, JwtIssuer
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
from naruszenia.slices.admin_review.domain.value_objects import (
    IncidentStatus,
    ListFilter,
    Pagination,
    RiskLevel,
)
from tests.slices.admin_review.conftest import make_detail

pytestmark = pytest.mark.bdd
scenarios("admin-review.feature")

_JWT_SECRET = "x" * 64
_JWT_CONFIG = JwtConfig(secret=_JWT_SECRET, access_ttl_minutes=15)
_ISSUER = JwtIssuer(config=_JWT_CONFIG)


@dataclass
class _State:
    incidents: dict[str, IncidentDetail] = field(default_factory=dict)
    audit: dict[uuid.UUID, list[AuditEventSummary]] = field(default_factory=dict)
    appended_events: list[AuditEntry] = field(default_factory=list)
    token: str | None = None
    response: Any = None
    response_json: Any = None
    enforce_if_match: bool = False


class _StateReader:
    def __init__(self, state: _State) -> None:
        self._state = state

    async def list(
        self, filter: ListFilter, pagination: Pagination
    ) -> tuple[list[IncidentSummary], int]:
        items = list(self._state.incidents.values())
        if filter.status is not None:
            items = [i for i in items if i.status is filter.status]
        if filter.risk_level is not None:
            items = [i for i in items if i.risk_level is filter.risk_level]
        if filter.date_from is not None:
            items = [i for i in items if i.report_date.date() >= filter.date_from]
        if filter.date_to is not None:
            items = [i for i in items if i.report_date.date() <= filter.date_to]
        if filter.reporter_email is not None:
            pat = filter.reporter_email.lower()
            items = [
                i for i in items if i.reporter_email is not None and pat in i.reporter_email.lower()
            ]
        total = len(items)
        paged = items[pagination.offset : pagination.offset + pagination.limit]
        summaries = [_detail_to_summary(d) for d in paged]
        return summaries, total

    async def get_by_public_id(self, public_id: str) -> IncidentDetail | None:
        return self._state.incidents.get(public_id)


class _StateMutator:
    def __init__(self, state: _State) -> None:
        self._state = state

    async def update_status(self, report_id: uuid.UUID, new_status: IncidentStatus) -> None:
        for pid, det in list(self._state.incidents.items()):
            if det.report_id == report_id:
                self._state.incidents[pid] = replace(det, status=new_status)

    async def update_risk_level(self, report_id: uuid.UUID, risk_level: RiskLevel) -> None:
        for pid, det in list(self._state.incidents.items()):
            if det.report_id == report_id:
                self._state.incidents[pid] = replace(det, risk_level=risk_level)

    async def update_supervisory_fields(
        self,
        report_id: uuid.UUID,
        supervisory_authority_notified: bool,
        supervisory_notification_date: date | None,
    ) -> None:
        for pid, det in list(self._state.incidents.items()):
            if det.report_id == report_id:
                self._state.incidents[pid] = replace(
                    det,
                    supervisory_authority_notified=supervisory_authority_notified,
                    supervisory_notification_date=supervisory_notification_date,
                )

    async def apply_patch_with_version_check(
        self,
        report_id: uuid.UUID,
        expected_version: int,
        *,
        status: IncidentStatus | None,
        risk_level: RiskLevel | None,
        supervisory_authority_notified: bool | None,
        supervisory_notification_date: date | None,
    ) -> int:
        for pid, det in list(self._state.incidents.items()):
            if det.report_id != report_id:
                continue
            if det.version != expected_version:
                return 0
            updated = det
            if status is not None:
                updated = replace(updated, status=status)
            if risk_level is not None:
                updated = replace(updated, risk_level=risk_level)
            if supervisory_authority_notified is not None:
                updated = replace(
                    updated,
                    supervisory_authority_notified=supervisory_authority_notified,
                    supervisory_notification_date=supervisory_notification_date,
                )
            updated = replace(updated, version=det.version + 1)
            self._state.incidents[pid] = updated
            return 1
        return 0


class _StateAuditReader:
    def __init__(self, state: _State) -> None:
        self._state = state

    async def list_for_incident(self, incident_id: uuid.UUID) -> list[AuditEventSummary]:
        return sorted(self._state.audit.get(incident_id, []), key=lambda e: e.created_at)


class _StateAuditLog:
    def __init__(self, state: _State) -> None:
        self._state = state

    async def append(self, entry: AuditEntry) -> None:
        self._state.appended_events.append(entry)


def _detail_to_summary(d: IncidentDetail) -> IncidentSummary:
    return IncidentSummary(
        report_id=d.report_id,
        public_id=d.public_id,
        status=d.status,
        risk_level=d.risk_level,
        report_date=d.report_date,
        incident_occurred_date=d.incident_occurred_date,
        reporter_email=d.reporter_email,
        reporter_anonymous=d.reporter_anonymous,
        org_name=d.org_name,
        breach_type=d.breach_type,
        incident_summary=d.incident_summary,
    )


def _build_client(state: _State) -> TestClient:
    reader = _StateReader(state)
    mutator = _StateMutator(state)
    audit_reader = _StateAuditReader(state)
    audit_log: AuditLog = _StateAuditLog(state)
    list_uc = make_list_incidents(reader)
    show_uc = make_show_incident(reader, audit_reader)
    update_uc = make_update_incident(reader, mutator, audit_reader, audit_log)
    show_audit_uc = make_show_audit(reader, audit_reader)
    app = FastAPI()
    app.include_router(
        make_admin_review_router(
            list_incidents=list_uc,
            show_incident=show_uc,
            update_incident=update_uc,
            show_audit=show_audit_uc,
            config=AdminReviewConfig(
                jwt_config=_JWT_CONFIG,
                enforce_if_match=state.enforce_if_match,
            ),
        )
    )
    return TestClient(app, raise_server_exceptions=True)


@pytest.fixture
def state() -> _State:
    return _State()


@pytest.fixture
def client(state: _State) -> TestClient:
    """Default client.

    Scenarios that toggle ``enforce_if_match`` after the fixture is built call
    the lazy ``_get_client`` helper which rebuilds the client from the current
    state. The default kept for backward compatibility with all pre-P1.4
    scenarios.
    """
    return _build_client(state)


def _get_client(state: _State) -> TestClient:
    """Return a fresh TestClient honouring the current ``state.enforce_if_match``."""
    return _build_client(state)


def _auth_headers(state: _State) -> dict[str, str]:
    if state.token is None:
        return {}
    return {"Authorization": f"Bearer {state.token}"}


# --- Authentication setup ---------------------------------------------------


@given("the admin is authenticated with a valid access token")
def given_valid_token(state: _State) -> None:
    state.token = _ISSUER.issue_access(subject=str(uuid.uuid4()))


@given("the admin sends no Authorization header")
def given_no_auth(state: _State) -> None:
    state.token = None


@given("the admin presents a token that expired one hour ago")
def given_expired_token(state: _State) -> None:
    now = int(datetime.now(tz=UTC).timestamp())
    payload = {
        "sub": str(uuid.uuid4()),
        "iat": now - 7200,
        "exp": now - 3600,
        "type": "access",
    }
    state.token = jwt.encode(payload, _JWT_SECRET, algorithm="HS256")


@given("the admin presents a token signed with the wrong secret")
def given_forged_token(state: _State) -> None:
    now = int(datetime.now(tz=UTC).timestamp())
    payload = {
        "sub": str(uuid.uuid4()),
        "iat": now,
        "exp": now + 900,
        "type": "access",
    }
    state.token = jwt.encode(payload, "y" * 64, algorithm="HS256")


# --- Fixture setup steps ---------------------------------------------------


@given("5 incidents exist in the database with various statuses")
def given_five_incidents(state: _State) -> None:
    statuses = [
        IncidentStatus.SUBMITTED,
        IncidentStatus.IN_REVIEW,
        IncidentStatus.PENDING_INFO,
        IncidentStatus.CLOSED_RESOLVED,
        IncidentStatus.ARCHIVED,
    ]
    for i, st in enumerate(statuses, start=1):
        pid = f"AHE-2026-{i:03d}"
        state.incidents[pid] = make_detail(pid, status=st)


@given(
    parsers.parse(
        '{many:d} incidents with status "{status_a}" and {other:d} with status "{status_b}" exist'
    )
)
def given_status_split(state: _State, many: int, status_a: str, other: int, status_b: str) -> None:
    counter = 1
    for _ in range(many):
        pid = f"AHE-2026-{counter:03d}"
        state.incidents[pid] = make_detail(pid, status=IncidentStatus(status_a))
        counter += 1
    for _ in range(other):
        pid = f"AHE-2026-{counter:03d}"
        state.incidents[pid] = make_detail(pid, status=IncidentStatus(status_b))
        counter += 1


@given(
    parsers.parse(
        '{many:d} incidents with risk_level "{risk_a}" and '
        '{other:d} with risk_level "{risk_b}" exist'
    )
)
def given_risk_split(state: _State, many: int, risk_a: str, other: int, risk_b: str) -> None:
    counter = 1
    for _ in range(many):
        pid = f"AHE-2026-{counter:03d}"
        state.incidents[pid] = make_detail(pid, risk_level=RiskLevel(risk_a))
        counter += 1
    for _ in range(other):
        pid = f"AHE-2026-{counter:03d}"
        state.incidents[pid] = make_detail(pid, risk_level=RiskLevel(risk_b))
        counter += 1


@given(parsers.parse('{three:d} incidents exist on dates "{d1}", "{d2}", "{d3}"'))
def given_three_dates(state: _State, three: int, d1: str, d2: str, d3: str) -> None:
    assert three == 3
    for i, ds in enumerate([d1, d2, d3], start=1):
        pid = f"AHE-2026-{i:03d}"
        det = make_detail(pid)
        new_date = datetime.fromisoformat(ds + "T12:00:00+00:00")
        state.incidents[pid] = replace(det, report_date=new_date)


@given(parsers.parse('an incident with status "{stt}" on date "{ds}" exists'))
def given_status_date_incident(state: _State, stt: str, ds: str) -> None:
    pid = f"AHE-2026-{len(state.incidents) + 1:03d}"
    det = make_detail(pid, status=IncidentStatus(stt))
    new_date = datetime.fromisoformat(ds + "T12:00:00+00:00")
    state.incidents[pid] = replace(det, report_date=new_date)


@given(parsers.parse("{n:d} incidents exist in the database"))
def given_n_incidents(state: _State, n: int) -> None:
    for i in range(1, n + 1):
        pid = f"AHE-2026-{i:03d}"
        state.incidents[pid] = make_detail(pid)


@given(parsers.parse('an incident with public_id "{public_id}" exists with two audit events'))
def given_incident_with_two_audits(state: _State, public_id: str) -> None:
    det = make_detail(public_id)
    state.incidents[public_id] = det
    state.audit[det.report_id] = [
        AuditEventSummary(
            event_id=uuid.uuid4(),
            event_type="INCIDENT_CREATED",
            actor_id=None,
            actor_ip=None,
            incident_id=det.report_id,
            created_at=datetime(2026, 5, 10, 12, 0, tzinfo=UTC),
            payload={},
        ),
        AuditEventSummary(
            event_id=uuid.uuid4(),
            event_type="STATUS_CHANGED",
            actor_id=None,
            actor_ip=None,
            incident_id=det.report_id,
            created_at=datetime(2026, 5, 10, 13, 0, tzinfo=UTC),
            payload={},
        ),
    ]


@given(parsers.parse('an incident with public_id "{public_id}" exists with status "{stt}"'))
def given_incident_with_status(state: _State, public_id: str, stt: str) -> None:
    state.incidents[public_id] = make_detail(public_id, status=IncidentStatus(stt))


@given(parsers.parse('an incident with public_id "{public_id}" exists'))
def given_incident(state: _State, public_id: str) -> None:
    state.incidents[public_id] = make_detail(public_id)


@given(parsers.parse('an incident with public_id "{public_id}" exists at version {ver:d}'))
def given_incident_at_version(state: _State, public_id: str, ver: int) -> None:
    """Seed an incident whose ``version`` column equals ``ver`` (P1.4)."""
    state.incidents[public_id] = make_detail(public_id, version=ver)


@given(
    parsers.parse(
        'an incident with public_id "{public_id}" exists at version {ver:d} with status "{stt}"'
    )
)
def given_incident_at_version_with_status(
    state: _State, public_id: str, ver: int, stt: str
) -> None:
    """Seed an incident with both a version and a non-default status."""
    state.incidents[public_id] = make_detail(public_id, status=IncidentStatus(stt), version=ver)


@given(parsers.parse("the enforce_if_match flag is {flag}"))
def given_enforce_if_match_flag(state: _State, flag: str) -> None:
    """Toggle the deprecation flag for the next PATCH (P1.4 / design D3)."""
    state.enforce_if_match = flag.strip().lower() == "true"


@given(
    parsers.parse(
        'an incident with public_id "{public_id}" with three audit events in time order exists'
    )
)
def given_incident_three_audits(state: _State, public_id: str) -> None:
    det = make_detail(public_id)
    state.incidents[public_id] = det
    base = datetime(2026, 5, 10, 12, 0, tzinfo=UTC)
    state.audit[det.report_id] = [
        AuditEventSummary(
            event_id=uuid.uuid4(),
            event_type=event_type,
            actor_id=None,
            actor_ip=None,
            incident_id=det.report_id,
            created_at=base + timedelta(hours=i),
            payload={},
        )
        for i, event_type in enumerate(["INCIDENT_CREATED", "STATUS_CHANGED", "NOTE_ADDED"])
    ]


@given(
    parsers.parse(
        'an incident with public_id "{public_id}" exists with an INCIDENT_CREATED event '
        "whose actor_ip is null"
    )
)
def given_incident_anon_audit(state: _State, public_id: str) -> None:
    det = make_detail(public_id)
    state.incidents[public_id] = det
    state.audit[det.report_id] = [
        AuditEventSummary(
            event_id=uuid.uuid4(),
            event_type="INCIDENT_CREATED",
            actor_id=None,
            actor_ip=None,
            incident_id=det.report_id,
            created_at=datetime(2026, 5, 10, 12, 0, tzinfo=UTC),
            payload={},
        )
    ]


@given(parsers.parse('an incident from "{email}" exists'))
def given_incident_from_email(state: _State, email: str) -> None:
    pid = f"AHE-2026-{len(state.incidents) + 1:03d}"
    state.incidents[pid] = make_detail(pid, reporter_email=email)


# --- Request execution -----------------------------------------------------


@when(parsers.parse('the admin GETs "{path}"'))
def when_get(state: _State, client: TestClient, path: str) -> None:
    state.response = client.get(path, headers=_auth_headers(state))
    try:
        state.response_json = state.response.json()
    except ValueError:
        state.response_json = None


@when(parsers.re(r'the admin PATCHes "(?P<path>[^"]+)" with body (?P<body>\{[^\}]*\})$'))
def when_patch(state: _State, client: TestClient, path: str, body: str) -> None:
    import json

    # Build a fresh client so changes to ``state.enforce_if_match`` are picked up.
    active_client = _get_client(state)
    state.response = active_client.patch(
        path, content=body, headers={**_auth_headers(state), "Content-Type": "application/json"}
    )
    try:
        state.response_json = state.response.json()
    except ValueError:
        state.response_json = None
    _ = json.loads(body)  # smoke parse for clarity
    _ = client  # silence unused-parameter; pytest-bdd injects ``client`` regardless


@when(
    parsers.re(
        r'the admin PATCHes "(?P<path>[^"]+)" with body (?P<body>\{[^\}]*\}) '
        r'and header If-Match "(?P<etag>[^"]+)"'
    )
)
def when_patch_with_if_match(
    state: _State, client: TestClient, path: str, body: str, etag: str
) -> None:
    """PATCH with an explicit ``If-Match`` header (chore-quality-pass P1.4)."""
    active_client = _get_client(state)
    state.response = active_client.patch(
        path,
        content=body,
        headers={
            **_auth_headers(state),
            "Content-Type": "application/json",
            "If-Match": etag,
        },
    )
    try:
        state.response_json = state.response.json()
    except ValueError:
        state.response_json = None
    _ = client  # silence unused-parameter linter


# --- Assertions ------------------------------------------------------------


@then(parsers.parse("the response status code is {code:d}"))
def then_status(state: _State, code: int) -> None:
    assert state.response.status_code == code, state.response.text


@then(parsers.parse('the response body field "{field}" equals {value:d}'))
def then_body_int_field(state: _State, field: str, value: int) -> None:
    assert state.response_json[field] == value


@then(parsers.parse('the response body field "{field}" equals "{value}"'))
def then_body_str_field(state: _State, field: str, value: str) -> None:
    assert state.response_json[field] == value


@then(parsers.parse('the response body field "{field}" equals true'))
def then_body_true(state: _State, field: str) -> None:
    assert state.response_json[field] is True


@then(parsers.parse('the response body field "{field}" has {count:d} elements'))
def then_field_has_count(state: _State, field: str, count: int) -> None:
    assert len(state.response_json[field]) == count


@then(parsers.parse('every item in the response has "{field}" equal to "{value}"'))
def then_every_item_field_value(state: _State, field: str, value: str) -> None:
    for item in state.response_json["items"]:
        assert item[field] == value


@then(parsers.parse('the response body has "{field}" equal to "{value}"'))
def then_body_field(state: _State, field: str, value: str) -> None:
    assert state.response_json[field] == value


@then(parsers.parse('one audit event of type "{event_type}" was appended'))
def then_one_audit_event(state: _State, event_type: str) -> None:
    matching = [e for e in state.appended_events if e.event_type.value == event_type]
    assert len(matching) == 1


@then("the items are sorted oldest-first")
def then_items_sorted(state: _State) -> None:
    items = state.response_json["items"]
    timestamps = [item["created_at"] for item in items]
    assert timestamps == sorted(timestamps)


@then(parsers.parse('no item in the response has actor_ip equal to "{ip}"'))
def then_no_item_has_ip(state: _State, ip: str) -> None:
    for item in state.response_json["items"]:
        assert item["actor_ip"] != ip


@then(parsers.parse('the response header "{name}" equals "{value}"'))
def then_response_header_equals(state: _State, name: str, value: str) -> None:
    """Assert response headers (used by P1.4 ETag + Deprecation checks)."""
    actual = state.response.headers.get(name.lower())
    assert actual == value, f"header {name}: expected {value!r}, got {actual!r}"


@then(parsers.parse("the response ETag is for version {ver:d}"))
def then_etag_for_version(state: _State, ver: int) -> None:
    """Quoting-friendly version-aware ETag check (P1.4)."""
    actual = state.response.headers.get("etag")
    assert actual == f'"{ver}"', f'ETag mismatch: got {actual!r}, want "{ver}"'


_PUBLIC_ID_RE = re.compile(r"^AHE-\d{4}-\d{3}$")


def _ignored_use(unused: Any = None) -> None:
    """Placeholder to keep imports referenced when needed by future tests."""
    del unused
