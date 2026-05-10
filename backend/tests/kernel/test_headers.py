from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from naruszenia.kernel.identity.config import Environment, Settings
from naruszenia.kernel.security.headers import add_security_headers


def _build_app(env: Environment) -> TestClient:
    settings = Settings(naruszenia_env=env)
    app = FastAPI(middleware=[add_security_headers(settings)])

    @app.get("/ping")
    def ping() -> dict[str, str]:
        return {"ok": "yes"}

    return TestClient(app)


def test_dev_response_has_base_headers_only() -> None:
    client = _build_app(Environment.development)
    r = client.get("/ping")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert "strict-transport-security" not in r.headers
    assert "content-security-policy" not in r.headers


def test_prod_response_includes_hsts_and_csp() -> None:
    client = _build_app(Environment.production)
    r = client.get("/ping")
    assert r.headers["strict-transport-security"].startswith("max-age=31536000")
    assert "default-src 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-frame-options"] == "DENY"


@pytest.mark.parametrize("env", [Environment.development, Environment.production])
def test_response_body_unchanged_by_middleware(env: Environment) -> None:
    client = _build_app(env)
    r = client.get("/ping")
    assert r.status_code == 200
    assert r.json() == {"ok": "yes"}
