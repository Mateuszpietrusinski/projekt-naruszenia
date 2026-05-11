"""BDD test binding for ``app-composition.feature``.

Builds the composed FastAPI app against a `TestClient` and asserts the
top-level invariants: the health endpoint responds, the public form is
mounted, admin endpoints require auth.

Real DB calls would require Postgres + Alembic; this layer stops at the
HTTP boundary so the composition assembly is verified independently of
storage. Each slice's own BDD already exercises its repository against
fakes; the slice-level integration tests cover real DB once Postgres is
wired into CI.
"""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when

from naruszenia.app.main import create_app
from naruszenia.kernel.identity.config import Settings

pytestmark = pytest.mark.bdd

scenarios("app-composition.feature")


@pytest.fixture
def bdd_ctx() -> dict[str, Any]:
    """Per-scenario scratch dict shared across Given/When/Then steps."""
    return {}


def _make_test_client() -> TestClient:
    """Build a TestClient against the assembled app with safe test settings.

    asyncpg engine construction does NOT connect; routes exercised here
    (/health, body-validation 422, 401-gated routes) never open a session,
    so a non-resolving Postgres host is safe and avoids requiring a live DB.
    """
    settings = Settings(
        database_url="postgresql+asyncpg://x:x@localhost:1/x",
        jwt_secret="x" * 64,  # type: ignore[arg-type]
    )
    app = create_app(settings)
    return TestClient(app)


@given("the composed FastAPI app")
def given_composed_app(bdd_ctx: dict[str, Any]) -> None:
    bdd_ctx["client"] = _make_test_client()


@when("GET /health")
def when_get_health(bdd_ctx: dict[str, Any]) -> None:
    bdd_ctx["response"] = bdd_ctx["client"].get("/health")


@when("POST /api/incidents with no body")
def when_post_incidents_empty(bdd_ctx: dict[str, Any]) -> None:
    bdd_ctx["response"] = bdd_ctx["client"].post("/api/incidents", json={})


@when("POST /api/auth/login with no body")
def when_post_login_empty(bdd_ctx: dict[str, Any]) -> None:
    bdd_ctx["response"] = bdd_ctx["client"].post("/api/auth/login", json={})


@when("GET /api/incidents without Authorization header")
def when_get_incidents_no_auth(bdd_ctx: dict[str, Any]) -> None:
    bdd_ctx["response"] = bdd_ctx["client"].get("/api/incidents")


@then(parsers.parse("the response is HTTP {code:d}"))
def then_response_code(bdd_ctx: dict[str, Any], code: int) -> None:
    assert bdd_ctx["response"].status_code == code, bdd_ctx["response"].text


@then(parsers.parse('the response body contains status "{value}"'))
def then_body_status(bdd_ctx: dict[str, Any], value: str) -> None:
    assert bdd_ctx["response"].json().get("status") == value


@then(parsers.parse('the response includes header "{name}" with value "{value}"'))
def then_header(bdd_ctx: dict[str, Any], name: str, value: str) -> None:
    assert bdd_ctx["response"].headers.get(name) == value, dict(bdd_ctx["response"].headers)
