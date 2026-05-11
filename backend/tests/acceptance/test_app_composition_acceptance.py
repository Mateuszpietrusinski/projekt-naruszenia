"""Acceptance test for the composed FastAPI app.

Covers: PRD-021.

Verifies the assembled monolith: every slice's router is mounted, security
headers are present, and the auth dependency rejects anonymous calls to
admin routes. Storage-touching scenarios live in per-slice BDDs; this layer
is the integration smoke for composition itself.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from naruszenia.app.main import create_app
from naruszenia.kernel.identity.config import Settings

pytestmark = pytest.mark.acceptance


def _client() -> TestClient:
    # asyncpg engine construction does NOT connect; routes exercised here
    # (/health, 401-gated routes, body-validation 422) never open a session,
    # so a non-resolving host is safe and avoids requiring a live DB.
    settings = Settings(
        database_url="postgresql+asyncpg://x:x@localhost:1/x",
        jwt_secret="x" * 64,  # type: ignore[arg-type]
    )
    return TestClient(create_app(settings))


def test_health_endpoint_returns_ok_with_security_headers() -> None:
    """Composed app: /health → 200, security headers present (PRD-021)."""
    response = _client().get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    # PRD-021: kernel security-headers middleware applied.
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.headers.get("x-frame-options") == "DENY"
    assert response.headers.get("referrer-policy") == "strict-origin-when-cross-origin"


def test_admin_endpoint_requires_authorization() -> None:
    """Composed app: protected routes return 401 without JWT."""
    response = _client().get("/api/incidents")
    assert response.status_code == 401


def test_public_intake_endpoint_is_mounted() -> None:
    """Composed app: POST /api/incidents reaches validation (422 not 404)."""
    response = _client().post("/api/incidents", json={})
    assert response.status_code == 422


def test_auth_login_endpoint_is_mounted() -> None:
    """Composed app: POST /api/auth/login reaches validation (422 not 404)."""
    response = _client().post("/api/auth/login", json={})
    assert response.status_code == 422
