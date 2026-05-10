"""BDD test binding for ``kernel.feature``.

Step definitions live in this module per pytest-bdd 8 conventions: decorators
register against the module that calls :func:`scenarios`. As more slices land,
each gets its own ``test_<slice>_bdd.py`` with its own steps; reusable helpers
move into ``tests/bdd/conftest.py``.
"""

from __future__ import annotations

import asyncio
from typing import Any
from unittest.mock import AsyncMock

import jwt
import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy.exc import SQLAlchemyError

from naruszenia.kernel.identity.config import Settings, get_settings
from naruszenia.kernel.identity.public_id import next_public_id
from naruszenia.kernel.observability.audit_event import AuditEntry, AuditEventType
from naruszenia.kernel.observability.sqlalchemy_audit_log import SqlalchemyAuditLog
from naruszenia.kernel.security.passwords import hash_password, verify_password
from naruszenia.kernel.security.rate_limiter import RateLimiterConfig
from naruszenia.kernel.security.tokens import (
    JwtConfig,
    JwtIssuer,
    decode_access,
    decode_refresh,
)

pytestmark = pytest.mark.bdd

scenarios("kernel.feature")


@pytest.fixture
def bdd_ctx() -> dict[str, Any]:
    """Per-scenario scratch dict shared across Given/When/Then steps."""
    return {}


# --- PublicId scenarios ----------------------------------------------------


@given(parsers.parse("the year is {year:d} and the last sequence number is {seq:d}"))
def given_year_and_seq(bdd_ctx: dict[str, Any], year: int, seq: int) -> None:
    bdd_ctx["year"] = year
    bdd_ctx["seq"] = seq


@when(parsers.parse("I call next_public_id with year {year:d} and last_seq {seq:d}"))
def when_next_public_id(bdd_ctx: dict[str, Any], year: int, seq: int) -> None:
    bdd_ctx["public_id"] = next_public_id(year, seq)


@when(
    parsers.parse(
        "I call next_public_id with year {year:d} and last_seq {seq:d} expecting ValueError"
    )
)
def when_next_public_id_invalid(bdd_ctx: dict[str, Any], year: int, seq: int) -> None:
    try:
        next_public_id(year, seq)
        bdd_ctx["raised"] = None
    except ValueError as exc:
        bdd_ctx["raised"] = exc


@then(parsers.parse('the result equals "{expected}"'))
def then_result_equals(bdd_ctx: dict[str, Any], expected: str) -> None:
    assert bdd_ctx["public_id"] == expected


@then("a ValueError is raised")
def then_value_error(bdd_ctx: dict[str, Any]) -> None:
    assert isinstance(bdd_ctx["raised"], ValueError)


# --- bcrypt scenario -------------------------------------------------------


@given(parsers.parse('a plain-text password "{plain}"'))
def given_password(bdd_ctx: dict[str, Any], plain: str) -> None:
    bdd_ctx["plain"] = plain


@when(parsers.parse("I hash the password with cost {cost:d}"))
def when_hash_password(bdd_ctx: dict[str, Any], cost: int) -> None:
    bdd_ctx["hashed"] = hash_password(bdd_ctx["plain"], cost=cost)


@then(parsers.parse('the returned hash starts with "{prefix}"'))
def then_hash_prefix(bdd_ctx: dict[str, Any], prefix: str) -> None:
    assert bdd_ctx["hashed"].startswith(prefix)


@then("verify_password with the same plain text returns True")
def then_verify_correct(bdd_ctx: dict[str, Any]) -> None:
    assert verify_password(bdd_ctx["plain"], bdd_ctx["hashed"]) is True


@then(parsers.parse('verify_password with the wrong plain text "{wrong}" returns False'))
def then_verify_wrong(bdd_ctx: dict[str, Any], wrong: str) -> None:
    assert verify_password(wrong, bdd_ctx["hashed"]) is False


# --- JWT scenarios ---------------------------------------------------------


@given(parsers.parse('a JwtConfig with secret "{secret}" and access_ttl_minutes {ttl:d}'))
def given_jwt_config(bdd_ctx: dict[str, Any], secret: str, ttl: int) -> None:
    bdd_ctx["jwt_config"] = JwtConfig(secret=secret, access_ttl_minutes=ttl)
    bdd_ctx["jwt_issuer"] = JwtIssuer(config=bdd_ctx["jwt_config"])


@when(parsers.parse('I issue an access token with subject "{subject}" and role "{role}"'))
def when_issue_access(bdd_ctx: dict[str, Any], subject: str, role: str) -> None:
    issuer: JwtIssuer = bdd_ctx["jwt_issuer"]
    bdd_ctx["access_token"] = issuer.issue_access(subject=subject, claims={"role": role})


@when(parsers.parse('I issue a refresh token with subject "{subject}"'))
def when_issue_refresh(bdd_ctx: dict[str, Any], subject: str) -> None:
    issuer: JwtIssuer = bdd_ctx["jwt_issuer"]
    bdd_ctx["refresh_token"] = issuer.issue_refresh(subject=subject)


@then(parsers.parse('decode_access returns sub "{expected_sub}" and role "{expected_role}"'))
def then_decode_access_claims(
    bdd_ctx: dict[str, Any], expected_sub: str, expected_role: str
) -> None:
    claims = decode_access(bdd_ctx["access_token"], bdd_ctx["jwt_config"])
    assert claims.sub == expected_sub
    assert claims.role == expected_role
    bdd_ctx["decoded_access"] = claims


@then("the AccessClaims exp is in the future")
def then_exp_in_future(bdd_ctx: dict[str, Any]) -> None:
    claims = bdd_ctx["decoded_access"]
    assert claims.exp > claims.iat


@when("I decode the token with decode_access expecting ExpiredSignatureError")
def when_decode_access_expired(bdd_ctx: dict[str, Any]) -> None:
    try:
        decode_access(bdd_ctx["access_token"], bdd_ctx["jwt_config"])
        bdd_ctx["raised"] = None
    except jwt.ExpiredSignatureError as exc:
        bdd_ctx["raised"] = exc


@then("ExpiredSignatureError is raised")
def then_expired_signature(bdd_ctx: dict[str, Any]) -> None:
    assert isinstance(bdd_ctx["raised"], jwt.ExpiredSignatureError)


@when("I decode the access token with decode_refresh expecting PyJWTError")
def when_decode_refresh_with_access(bdd_ctx: dict[str, Any]) -> None:
    try:
        decode_refresh(bdd_ctx["access_token"], bdd_ctx["jwt_config"])
        bdd_ctx["raised"] = None
    except jwt.PyJWTError as exc:
        bdd_ctx["raised"] = exc


@when("I decode the refresh token with decode_access expecting PyJWTError")
def when_decode_access_with_refresh(bdd_ctx: dict[str, Any]) -> None:
    try:
        decode_access(bdd_ctx["refresh_token"], bdd_ctx["jwt_config"])
        bdd_ctx["raised"] = None
    except jwt.PyJWTError as exc:
        bdd_ctx["raised"] = exc


@then("a PyJWTError subclass is raised")
def then_pyjwt_error(bdd_ctx: dict[str, Any]) -> None:
    assert isinstance(bdd_ctx["raised"], jwt.PyJWTError)


# --- AuditLog adapter scenarios -------------------------------------------


@given("a SqlalchemyAuditLog bound to a mocked async session")
def given_audit_log_with_mock_session(bdd_ctx: dict[str, Any]) -> None:
    bdd_ctx["session"] = AsyncMock()
    bdd_ctx["audit_log"] = SqlalchemyAuditLog(session=bdd_ctx["session"])


@given("a SqlalchemyAuditLog bound to a broken mocked session that raises SQLAlchemyError")
def given_audit_log_broken_session(bdd_ctx: dict[str, Any]) -> None:
    session = AsyncMock()
    session.execute.side_effect = SQLAlchemyError("simulated broken session")
    bdd_ctx["session"] = session
    bdd_ctx["audit_log"] = SqlalchemyAuditLog(session=session)


@given(parsers.parse("an AuditEntry with event_type {event_type}"))
def given_audit_entry(bdd_ctx: dict[str, Any], event_type: str) -> None:
    bdd_ctx["entry"] = AuditEntry(event_type=AuditEventType[event_type])


@when("I call audit_log.append with the entry")
def when_append(bdd_ctx: dict[str, Any]) -> None:
    log: SqlalchemyAuditLog = bdd_ctx["audit_log"]
    asyncio.run(log.append(bdd_ctx["entry"]))


@when("I call audit_log.append expecting SQLAlchemyError")
def when_append_expect_error(bdd_ctx: dict[str, Any]) -> None:
    log: SqlalchemyAuditLog = bdd_ctx["audit_log"]
    try:
        asyncio.run(log.append(bdd_ctx["entry"]))
        bdd_ctx["raised"] = None
    except SQLAlchemyError as exc:
        bdd_ctx["raised"] = exc


@then("the session executed exactly one statement")
def then_session_executed_once(bdd_ctx: dict[str, Any]) -> None:
    session = bdd_ctx["session"]
    assert session.execute.await_count == 1


@then("SQLAlchemyError propagates to the caller")
def then_sqlalchemy_error_propagates(bdd_ctx: dict[str, Any]) -> None:
    assert isinstance(bdd_ctx["raised"], SQLAlchemyError)


# --- RateLimiter scenarios -------------------------------------------------


class _FakeRateLimiter:
    """In-memory limiter that satisfies the ``RateLimiter`` Protocol structurally."""

    def __init__(self) -> None:
        self._counters: dict[str, int] = {}

    def is_rate_limited(self, key: str, config: RateLimiterConfig) -> bool:
        max_per_minute = int(config.limit.split("/")[0])
        n = self._counters.get(key, 0) + 1
        self._counters[key] = n
        return n > max_per_minute


@given(parsers.parse('a fake in-memory rate limiter with limit "{limit}"'))
def given_fake_limiter(bdd_ctx: dict[str, Any], limit: str) -> None:
    bdd_ctx["limiter"] = _FakeRateLimiter()
    bdd_ctx["limiter_cfg"] = RateLimiterConfig(limit=limit)


@when(parsers.parse('{n:d} requests arrive from "{ip}" within one minute'))
def when_n_requests(bdd_ctx: dict[str, Any], n: int, ip: str) -> None:
    limiter: _FakeRateLimiter = bdd_ctx["limiter"]
    cfg: RateLimiterConfig = bdd_ctx["limiter_cfg"]
    bdd_ctx["limit_results"] = [limiter.is_rate_limited(ip, cfg) for _ in range(n)]


@then(parsers.parse("all {n:d} is_rate_limited calls return False"))
def then_all_calls_false(bdd_ctx: dict[str, Any], n: int) -> None:
    results = bdd_ctx["limit_results"]
    assert len(results) == n
    assert all(r is False for r in results)


@then(parsers.parse("the {n:d}th is_rate_limited call returns True"))
def then_nth_call_true(bdd_ctx: dict[str, Any], n: int) -> None:
    results = bdd_ctx["limit_results"]
    assert results[n - 1] is True


# --- Settings scenarios ---------------------------------------------------


@given(
    parsers.parse(
        'environment variables NARUSZENIA_ENV "{env}" and JWT_SECRET "{secret}"'
        " and an unknown key"
    )
)
def given_env_with_unknown_key(
    bdd_ctx: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    env: str,
    secret: str,
) -> None:
    monkeypatch.setenv("NARUSZENIA_ENV", env)
    monkeypatch.setenv("JWT_SECRET", secret)
    monkeypatch.setenv("UNKNOWN_KEY", "ignored")
    get_settings.cache_clear()
    bdd_ctx["expected_secret"] = secret


@given("a clean environment with no NARUSZENIA_ENV variable")
def given_clean_env(bdd_ctx: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NARUSZENIA_ENV", raising=False)
    monkeypatch.delenv("JWT_SECRET", raising=False)
    # chdir to a tmp dir so .env in cwd is not picked up by SettingsConfigDict
    monkeypatch.chdir("/tmp")
    get_settings.cache_clear()


@when("I instantiate Settings")
def when_instantiate_settings(bdd_ctx: dict[str, Any]) -> None:
    bdd_ctx["settings"] = Settings(_env_file=None)  # type: ignore[call-arg]


@then(parsers.parse("settings.naruszenia_env equals {env}"))
def then_env(bdd_ctx: dict[str, Any], env: str) -> None:
    s: Settings = bdd_ctx["settings"]
    assert s.naruszenia_env.value == env


@then(parsers.parse('settings.jwt_secret equals "{expected}"'))
def then_jwt_secret(bdd_ctx: dict[str, Any], expected: str) -> None:
    s: Settings = bdd_ctx["settings"]
    assert s.jwt_secret.get_secret_value() == expected


@then("no validation error was raised")
def then_no_validation_error(bdd_ctx: dict[str, Any]) -> None:
    assert bdd_ctx["settings"] is not None


@then(parsers.parse("settings.intake_rate_limit_per_minute equals {n:d}"))
def then_intake_limit(bdd_ctx: dict[str, Any], n: int) -> None:
    assert bdd_ctx["settings"].intake_rate_limit_per_minute == n


@then(parsers.parse("settings.login_rate_limit_per_minute equals {n:d}"))
def then_login_limit(bdd_ctx: dict[str, Any], n: int) -> None:
    assert bdd_ctx["settings"].login_rate_limit_per_minute == n


@then("settings.is_production is False")
def then_not_production(bdd_ctx: dict[str, Any]) -> None:
    assert bdd_ctx["settings"].is_production is False
