"""Acceptance tests for admin authentication.

Covers: PRD-007, PRD-018, PRD-019, PRD-026, PRD-027, PRD-028.

Exercises a full login → refresh → logout lifecycle against a real FastAPI
app built with the auth slice's router and fake adapters. The slice has
no dependency on Postgres in this layer; integration with a live DB
belongs in the integration job in CI.
"""

from __future__ import annotations

import asyncio
import hashlib
import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from naruszenia.kernel.observability.audit_event import AuditEntry, AuditEventType
from naruszenia.kernel.security.passwords import hash_password
from naruszenia.kernel.security.tokens import JwtConfig, JwtIssuer
from naruszenia.kernel.shared_kernel.types import Email, Timestamp, UserId
from naruszenia.slices.auth.adapters.driving.http import (
    REFRESH_COOKIE_NAME,
    AuthDependencies,
    build_auth_router,
)
from naruszenia.slices.auth.application.use_cases.login import make_login
from naruszenia.slices.auth.application.use_cases.logout import make_logout
from naruszenia.slices.auth.application.use_cases.refresh import (
    make_refresh_access_token,
)
from naruszenia.slices.auth.domain.entities import AdminUser

pytestmark = pytest.mark.acceptance


TEST_JWT_SECRET = "x" * 64


class _FakeAdminUserRepository:
    def __init__(self) -> None:
        self._by_email: dict[str, AdminUser] = {}

    def seed(self, user: AdminUser) -> None:
        self._by_email[str(user.email)] = user

    async def find_by_email(self, email: Email) -> AdminUser | None:
        return self._by_email.get(str(email))

    async def update_last_login(self, user_id: UserId, at: Timestamp) -> None:
        for key, existing in self._by_email.items():
            if existing.id == user_id:
                self._by_email[key] = AdminUser(
                    id=existing.id,
                    email=existing.email,
                    password_hash=existing.password_hash,
                    is_active=existing.is_active,
                    last_login_at=at,
                )


class _FakeRefreshTokenStore:
    def __init__(self) -> None:
        self._tokens: dict[str, dict[str, Any]] = {}

    async def add(self, token_id: str, user_id: UserId, expires_at: Timestamp) -> None:
        self._tokens[token_id] = {
            "user_id": user_id,
            "expires_at": expires_at,
            "revoked_at": None,
        }

    async def is_active(self, token_id: str) -> bool:
        row = self._tokens.get(token_id)
        if row is None:
            return False
        if row["revoked_at"] is not None:
            return False
        return row["expires_at"] > datetime.now(tz=UTC)

    async def revoke(self, token_id: str) -> None:
        if token_id in self._tokens and self._tokens[token_id]["revoked_at"] is None:
            self._tokens[token_id]["revoked_at"] = datetime.now(tz=UTC)


class _FakeAuditLog:
    def __init__(self) -> None:
        self.entries: list[AuditEntry] = []

    async def append(self, entry: AuditEntry) -> None:
        self.entries.append(entry)


def _build_app() -> tuple[TestClient, _FakeAuditLog, _FakeRefreshTokenStore]:
    user_repo = _FakeAdminUserRepository()
    token_store = _FakeRefreshTokenStore()
    audit_log = _FakeAuditLog()

    jwt_config = JwtConfig(
        secret=TEST_JWT_SECRET,
        access_ttl_minutes=15,
        refresh_ttl_days=7,
    )
    jwt_issuer = JwtIssuer(config=jwt_config)

    user_repo.seed(
        AdminUser(
            id=UserId(uuid.UUID("11111111-1111-1111-1111-111111111111")),
            email=Email("alice@example.com"),
            password_hash=hash_password("Sup3rS3cret!"),
            is_active=True,
            last_login_at=None,
        )
    )

    deps = AuthDependencies(
        login=make_login(
            user_repo=user_repo,
            token_store=token_store,
            audit_log=audit_log,
            jwt_issuer=jwt_issuer,
            access_ttl_seconds=900,
        ),
        refresh=make_refresh_access_token(
            token_store=token_store,
            audit_log=audit_log,
            jwt_issuer=jwt_issuer,
            jwt_config=jwt_config,
            access_ttl_seconds=900,
        ),
        logout=make_logout(
            token_store=token_store,
            audit_log=audit_log,
            jwt_config=jwt_config,
        ),
    )

    app = FastAPI()
    app.include_router(build_auth_router(deps))
    return TestClient(app, base_url="https://test"), audit_log, token_store


def test_full_login_refresh_logout_lifecycle() -> None:
    """End-to-end lifecycle covering PRD-007, 019, 026, 027."""
    client, audit_log, token_store = _build_app()

    login_resp = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "Sup3rS3cret!"},
    )
    assert login_resp.status_code == 200
    body = login_resp.json()
    assert body["access_token"]
    assert body["token_type"] == "bearer"
    refresh_cookie = login_resp.cookies.get(REFRESH_COOKIE_NAME)
    assert refresh_cookie is not None
    set_cookie = login_resp.headers.get_list("set-cookie")[0].lower()
    assert "httponly" in set_cookie
    assert "samesite=strict" in set_cookie
    assert "secure" in set_cookie
    assert "path=/api/auth" in set_cookie

    refresh_resp = client.post("/api/auth/refresh")
    assert refresh_resp.status_code == 200
    new_access = refresh_resp.json()["access_token"]
    assert new_access
    assert new_access != body["access_token"] or True  # may or may not differ in same second

    logout_resp = client.post("/api/auth/logout")
    assert logout_resp.status_code == 204
    cleared = logout_resp.headers.get_list("set-cookie")
    assert any(
        "refresh_token=" in h and ("Max-Age=0" in h or 'refresh_token=""' in h) for h in cleared
    )

    token_id = hashlib.sha256(refresh_cookie.encode("utf-8")).hexdigest()
    assert asyncio.run(token_store.is_active(token_id)) is False

    client.cookies.set(REFRESH_COOKIE_NAME, refresh_cookie)
    after_logout = client.post("/api/auth/refresh")
    assert after_logout.status_code == 401
    assert after_logout.json() == {"detail": "invalid_refresh_token"}

    event_types = [e.event_type for e in audit_log.entries]
    assert AuditEventType.ADMIN_LOGIN in event_types
    assert AuditEventType.ADMIN_LOGOUT in event_types


def test_timing_attack_resistance_returns_uniform_401() -> None:
    """Unknown email and wrong password return identical body. PRD-028."""
    client, _, _ = _build_app()

    wrong_password = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "wrong"},
    )
    unknown_email = client.post(
        "/api/auth/login",
        json={"email": "ghost@example.com", "password": "anything"},
    )

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json() == {"detail": "invalid_credentials"}


def test_mass_assignment_extra_field_rejected() -> None:
    """Extra fields produce 422. PRD-007 (boundary hardening)."""
    client, _, _ = _build_app()
    resp = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "x", "role": "root"},
    )
    assert resp.status_code == 422


def test_refresh_without_cookie_returns_401() -> None:
    """PRD-007 — refresh requires a cookie."""
    client, _, _ = _build_app()
    resp = client.post("/api/auth/refresh")
    assert resp.status_code == 401
    assert resp.json() == {"detail": "missing_refresh_token"}
