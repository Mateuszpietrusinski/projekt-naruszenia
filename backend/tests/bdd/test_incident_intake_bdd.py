"""BDD test binding for ``incident-intake.feature``.

23 scenarios from ``openspec/changes/slice-incident-intake/specs/incident-intake.md``.
Step definitions live in this module per pytest-bdd 8 conventions: decorators
register against the module that calls :func:`scenarios`.

The HTTP app under test is built with a fake repository and event publisher
so the suite stays fast and deterministic — no PostgreSQL, no slowapi.
"""

from __future__ import annotations

import asyncio
import functools
import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any, cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when

from naruszenia.kernel.shared_kernel.events import DomainEvent
from naruszenia.kernel.shared_kernel.types import Timestamp
from naruszenia.slices.incident_intake.adapters.driving.http import (
    IntakeConfig,
    make_incident_router,
)
from naruszenia.slices.incident_intake.application.use_cases.submit_incident import (
    make_submit_incident,
)
from naruszenia.slices.incident_intake.domain.entities import IncidentReport
from naruszenia.slices.incident_intake.domain.events import IncidentSubmitted

pytestmark = pytest.mark.bdd

scenarios("incident-intake.feature")


# --- fakes ----------------------------------------------------------------


@dataclass
class FakeRepo:
    """Fake :class:`IncidentRepository` with in-memory state."""

    saved: list[IncidentReport] = field(default_factory=list)
    sequences: dict[int, int] = field(default_factory=dict)

    async def save(self, report: IncidentReport) -> IncidentReport:
        self.saved.append(report)
        return report

    async def next_sequence(self, year: int) -> int:
        self.sequences[year] = self.sequences.get(year, 0) + 1
        return self.sequences[year]


@dataclass
class FakeEvents:
    """Fake :class:`EventPublisher` capturing every published event."""

    published: list[DomainEvent] = field(default_factory=list)

    def publish(self, event: DomainEvent) -> None:
        self.published.append(event)


@dataclass
class FakeClock:
    """Fake :class:`Clock` returning a fixed instant."""

    fixed: datetime = field(default_factory=lambda: datetime.now(tz=UTC).replace(microsecond=0))

    def now(self) -> Timestamp:
        return cast(Timestamp, self.fixed)


@dataclass
class FakeLimiter:
    """Synchronous slowapi-shaped fake.

    Counts requests by client-host header (``x-forwarded-for`` not used in
    TestClient defaults; we read ``client.host`` via the X-Test-IP header
    set by the BDD steps).
    """

    cap_per_minute: int
    counters: dict[str, int] = field(default_factory=dict)

    def limit(self, _string: str) -> Any:
        """Return a decorator wiring the per-IP counter.

        ``functools.wraps`` preserves the wrapped function's signature so
        FastAPI's dependency introspection still works.
        """

        def decorator(fn: Any) -> Any:
            @functools.wraps(fn)
            async def wrapped(*args: Any, **kwargs: Any) -> Any:
                from fastapi import HTTPException, Request

                request: Request | None = None
                for arg in args:
                    if isinstance(arg, Request):
                        request = arg
                        break
                if request is None:
                    request = kwargs.get("request")
                if request is None:
                    return await fn(*args, **kwargs)
                ip = request.headers.get("x-test-ip") or (
                    request.client.host if request.client else "unknown"
                )
                self.counters[ip] = self.counters.get(ip, 0) + 1
                if self.counters[ip] > self.cap_per_minute:
                    raise HTTPException(status_code=429, detail="rate limit exceeded")
                return await fn(*args, **kwargs)

            return wrapped

        return decorator


@pytest.fixture
def bdd_ctx() -> dict[str, Any]:
    """Per-scenario shared scratch dict."""
    return {}


# --- helpers --------------------------------------------------------------


def _valid_payload(**overrides: Any) -> dict[str, Any]:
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
        "incident_occurred_date": str(date.today() - timedelta(days=2)),
        "incident_occurred_time": "10:30",
        "incident_detected_date": str(date.today() - timedelta(days=1)),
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
        "risk_justification": (
            "Contact data of ~120 customers exposed for under 24h; no exfiltration evidence."
        ),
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


def _build_app(
    repo: FakeRepo,
    events: FakeEvents,
    clock: FakeClock,
    limiter: FakeLimiter | None = None,
) -> TestClient:
    use_case = make_submit_incident(repo=repo, events=events, clock=clock)
    app = FastAPI()
    router = make_incident_router(
        use_case=use_case,
        config=IntakeConfig(rate_limit_per_minute=limiter.cap_per_minute if limiter else 1000),
        limiter=limiter,
    )
    app.include_router(router)
    return TestClient(app)


# --- Given steps ----------------------------------------------------------


@given("the public incident submission endpoint is mounted")
def given_endpoint_mounted(bdd_ctx: dict[str, Any]) -> None:
    bdd_ctx["repo"] = FakeRepo()
    bdd_ctx["events"] = FakeEvents()
    bdd_ctx["clock"] = FakeClock()
    bdd_ctx["client"] = _build_app(bdd_ctx["repo"], bdd_ctx["events"], bdd_ctx["clock"])


@given("the public incident submission endpoint is mounted with a fresh repository")
def given_endpoint_fresh(bdd_ctx: dict[str, Any]) -> None:
    given_endpoint_mounted(bdd_ctx)


@given(
    parsers.parse(
        "the public incident submission endpoint is mounted with a fake limiter capped at {cap:d}"
    )
)
def given_endpoint_with_limiter(bdd_ctx: dict[str, Any], cap: int) -> None:
    bdd_ctx["repo"] = FakeRepo()
    bdd_ctx["events"] = FakeEvents()
    bdd_ctx["clock"] = FakeClock()
    bdd_ctx["limiter"] = FakeLimiter(cap_per_minute=cap)
    bdd_ctx["client"] = _build_app(
        bdd_ctx["repo"], bdd_ctx["events"], bdd_ctx["clock"], bdd_ctx["limiter"]
    )


@given("the reporter prepares a valid anonymous payload")
def given_anonymous_payload(bdd_ctx: dict[str, Any]) -> None:
    bdd_ctx["payload"] = _valid_payload()


@given(parsers.parse('the reporter prepares a valid identified payload with email "{email}"'))
def given_identified_payload(bdd_ctx: dict[str, Any], email: str) -> None:
    bdd_ctx["payload"] = _valid_payload(
        reporter_anonymous=False,
        reporter_first_name="Anna",
        reporter_last_name="Kowalska",
        reporter_email=email,
        reporter_role="EMPLOYEE",
    )


@given(parsers.parse('the reporter sets report_type to "{value}"'))
def given_report_type(bdd_ctx: dict[str, Any], value: str) -> None:
    bdd_ctx["payload"]["report_type"] = value


@given(parsers.parse('the reporter sets breach_cause to "{value}"'))
def given_breach_cause(bdd_ctx: dict[str, Any], value: str) -> None:
    bdd_ctx["payload"]["breach_cause"] = value


@given(parsers.parse('the reporter sets breach_cause_detail to "{value}"'))
def given_breach_cause_detail(bdd_ctx: dict[str, Any], value: str) -> None:
    bdd_ctx["payload"]["breach_cause_detail"] = value


@given(parsers.parse('the reporter sets affected_persons_count_estimate to "{value}"'))
def given_count(bdd_ctx: dict[str, Any], value: str) -> None:
    bdd_ctx["payload"]["affected_persons_count_estimate"] = value


@given(parsers.parse('the reporter sets reporter_email to "{value}"'))
def given_reporter_email(bdd_ctx: dict[str, Any], value: str) -> None:
    bdd_ctx["payload"]["reporter_email"] = value


@given(parsers.parse('the reporter omits the field "{field_name}"'))
def given_omit_field(bdd_ctx: dict[str, Any], field_name: str) -> None:
    bdd_ctx["payload"].pop(field_name, None)


@given(parsers.parse("the reporter sets incident_detected_date {days:d} days before today"))
def given_detected_days_before(bdd_ctx: dict[str, Any], days: int) -> None:
    fixed: datetime = bdd_ctx["clock"].fixed
    target = (fixed - timedelta(days=days)).date()
    bdd_ctx["payload"]["incident_detected_date"] = str(target)
    bdd_ctx["payload"]["incident_occurred_date"] = str(target - timedelta(days=1))


@given(parsers.parse('the reporter sets notification_delay_reason to "{value}"'))
def given_delay_reason(bdd_ctx: dict[str, Any], value: str) -> None:
    bdd_ctx["payload"]["notification_delay_reason"] = value


@given(parsers.parse('the reporter sets affected_data_categories to "{value}"'))
def given_data_categories(bdd_ctx: dict[str, Any], value: str) -> None:
    bdd_ctx["payload"]["affected_data_categories"] = [value]


@given(parsers.parse("the reporter sets special_categories_art9 to {value}"))
def given_special_cats(bdd_ctx: dict[str, Any], value: str) -> None:
    bdd_ctx["payload"]["special_categories_art9"] = value.lower() == "true"


@given(parsers.parse("the reporter sets data_encrypted to {value}"))
def given_data_encrypted(bdd_ctx: dict[str, Any], value: str) -> None:
    bdd_ctx["payload"]["data_encrypted"] = value.lower() == "true"


@given(parsers.parse("the reporter sets consent_data_processing to {value}"))
def given_consent(bdd_ctx: dict[str, Any], value: str) -> None:
    bdd_ctx["payload"]["consent_data_processing"] = value.lower() == "true"


@given(parsers.parse("the reporter sets declaration_truthfulness to {value}"))
def given_decl(bdd_ctx: dict[str, Any], value: str) -> None:
    bdd_ctx["payload"]["declaration_truthfulness"] = value.lower() == "true"


@given(parsers.parse("the reporter sets subjects_notified to {value}"))
def given_subjects_notified(bdd_ctx: dict[str, Any], value: str) -> None:
    bdd_ctx["payload"]["subjects_notified"] = value.lower() == "true"


@given(parsers.parse('the reporter sets subjects_notification_reason to "{value}"'))
def given_subjects_reason(bdd_ctx: dict[str, Any], value: str) -> None:
    bdd_ctx["payload"]["subjects_notification_reason"] = value


@given(parsers.parse("the reporter sets supervisory_authority_notified to {value}"))
def given_supervisory_notified(bdd_ctx: dict[str, Any], value: str) -> None:
    bdd_ctx["payload"]["supervisory_authority_notified"] = value.lower() == "true"


@given(parsers.parse("the reporter sets supervisory_notification_date {days:d} day after today"))
def given_supervisory_date_future(bdd_ctx: dict[str, Any], days: int) -> None:
    fixed: datetime = bdd_ctx["clock"].fixed
    target = (fixed + timedelta(days=days)).date()
    bdd_ctx["payload"]["supervisory_notification_date"] = str(target)


# --- When steps -----------------------------------------------------------


@when("the reporter submits the form")
def when_submit(bdd_ctx: dict[str, Any]) -> None:
    client: TestClient = bdd_ctx["client"]
    response = client.post("/api/incidents", json=bdd_ctx["payload"])
    bdd_ctx["response"] = response


@when("the reporter submits the form again")
def when_submit_again(bdd_ctx: dict[str, Any]) -> None:
    when_submit(bdd_ctx)


@when(parsers.parse('the reporter submits the form {n:d} times from IP "{ip}"'))
def when_submit_n_times(bdd_ctx: dict[str, Any], n: int, ip: str) -> None:
    client: TestClient = bdd_ctx["client"]
    responses = []
    for _ in range(n):
        responses.append(
            client.post(
                "/api/incidents",
                json=bdd_ctx["payload"],
                headers={"x-test-ip": ip},
            )
        )
    bdd_ctx["responses"] = responses
    bdd_ctx["response"] = responses[-1]


@when(parsers.parse('the reporter submits the form once more from IP "{ip}"'))
def when_submit_once_more(bdd_ctx: dict[str, Any], ip: str) -> None:
    client: TestClient = bdd_ctx["client"]
    bdd_ctx["response"] = client.post(
        "/api/incidents",
        json=bdd_ctx["payload"],
        headers={"x-test-ip": ip},
    )


@when(parsers.parse('the reporter submits the form once from IP "{ip}"'))
def when_submit_once_from_ip(bdd_ctx: dict[str, Any], ip: str) -> None:
    when_submit_once_more(bdd_ctx, ip)


# --- Then steps -----------------------------------------------------------


@then(parsers.parse("the response status code is {code:d}"))
def then_status(bdd_ctx: dict[str, Any], code: int) -> None:
    assert bdd_ctx["response"].status_code == code, bdd_ctx["response"].text


@then(parsers.parse('the response body contains a public_id matching "{pattern}"'))
def then_public_id_matches(bdd_ctx: dict[str, Any], pattern: str) -> None:
    body = bdd_ctx["response"].json()
    assert re.search(pattern, body["public_id"]) is not None


@then(parsers.parse('the response status field is "{value}"'))
def then_status_field(bdd_ctx: dict[str, Any], value: str) -> None:
    assert bdd_ctx["response"].json()["status"] == value


@then("the saved record reporter_first_name is null")
def then_first_name_null(bdd_ctx: dict[str, Any]) -> None:
    assert bdd_ctx["repo"].saved[-1].reporter_first_name is None


@then("the saved record reporter_email is null")
def then_email_null(bdd_ctx: dict[str, Any]) -> None:
    assert bdd_ctx["repo"].saved[-1].reporter_email is None


@then(parsers.parse('the saved record reporter_email is "{value}"'))
def then_email_value(bdd_ctx: dict[str, Any], value: str) -> None:
    assert bdd_ctx["repo"].saved[-1].reporter_email == value


@then("the saved record reporter_anonymous is false")
def then_reporter_anonymous_false(bdd_ctx: dict[str, Any]) -> None:
    assert bdd_ctx["repo"].saved[-1].reporter_anonymous is False


@then("the response computed_risk_level is HIGH or VERY_HIGH")
def then_risk_high(bdd_ctx: dict[str, Any]) -> None:
    assert bdd_ctx["response"].json()["computed_risk_level"] in {"HIGH", "VERY_HIGH"}


@then(parsers.parse('the response computed_risk_level is "{value}"'))
def then_risk_value(bdd_ctx: dict[str, Any], value: str) -> None:
    assert bdd_ctx["response"].json()["computed_risk_level"] == value


@then(parsers.parse('the response public_id ends with "{suffix}"'))
def then_public_id_ends(bdd_ctx: dict[str, Any], suffix: str) -> None:
    assert bdd_ctx["response"].json()["public_id"].endswith(suffix)


@then("exactly one IncidentSubmitted event was published")
def then_one_event(bdd_ctx: dict[str, Any]) -> None:
    events = [e for e in bdd_ctx["events"].published if isinstance(e, IncidentSubmitted)]
    assert len(events) == 1


@then(parsers.parse("all {n:d} responses have status code {code:d}"))
def then_all_status(bdd_ctx: dict[str, Any], n: int, code: int) -> None:
    responses = bdd_ctx["responses"]
    assert len(responses) == n
    for r in responses:
        assert r.status_code == code, r.text


@then(parsers.parse("the last response status code is {code:d}"))
def then_last_status(bdd_ctx: dict[str, Any], code: int) -> None:
    assert bdd_ctx["response"].status_code == code, bdd_ctx["response"].text


@then(parsers.parse('the response detail[0] loc is "{expected}"'))
def then_detail_loc(bdd_ctx: dict[str, Any], expected: str) -> None:
    body = bdd_ctx["response"].json()
    detail = body.get("detail")
    assert isinstance(detail, list) and len(detail) >= 1, body
    actual = ".".join(str(p) for p in detail[0].get("loc", []))
    assert actual == expected, actual


@then(parsers.parse('the response detail[0] type is "{expected}"'))
def then_detail_type(bdd_ctx: dict[str, Any], expected: str) -> None:
    body = bdd_ctx["response"].json()
    detail = body.get("detail")
    assert isinstance(detail, list) and len(detail) >= 1, body
    assert detail[0].get("type") == expected, detail[0]


# Silence unused-import warnings for asyncio (kept in case async fakes need it)
_ = asyncio
