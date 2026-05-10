"""Shared fixtures for auth slice tests.

Provides:
    - ``fake_user_repo``: dict-backed AdminUserRepository.
    - ``fake_token_store``: dict-backed RefreshTokenStore (revocability included).
    - ``fake_audit_log``: list-backed AuditLog.
    - ``jwt_config``/``jwt_issuer``: real kernel JwtIssuer with a long enough secret.
    - ``alice``: a real seeded AdminUser with bcrypt password hash.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from naruszenia.kernel.observability.audit_event import AuditEntry
from naruszenia.kernel.security.passwords import hash_password
from naruszenia.kernel.security.tokens import JwtConfig, JwtIssuer
from naruszenia.kernel.shared_kernel.types import Email, Timestamp, UserId
from naruszenia.slices.auth.domain.entities import AdminUser

TEST_JWT_SECRET = "x" * 64  # min 32 bytes for HS256


@pytest.fixture
def jwt_config() -> JwtConfig:
    return JwtConfig(
        secret=TEST_JWT_SECRET,
        access_ttl_minutes=15,
        refresh_ttl_days=7,
    )


@pytest.fixture
def jwt_issuer(jwt_config: JwtConfig) -> JwtIssuer:
    return JwtIssuer(config=jwt_config)


@pytest.fixture
def alice_id() -> UserId:
    return UserId(uuid.UUID("11111111-1111-1111-1111-111111111111"))


@pytest.fixture
def alice(alice_id: UserId) -> AdminUser:
    return AdminUser(
        id=alice_id,
        email=Email("alice@example.com"),
        password_hash=hash_password("Sup3rS3cret!"),
        is_active=True,
        last_login_at=None,
    )


@pytest.fixture
def bob_id() -> UserId:
    return UserId(uuid.UUID("22222222-2222-2222-2222-222222222222"))


@pytest.fixture
def bob_inactive(bob_id: UserId) -> AdminUser:
    return AdminUser(
        id=bob_id,
        email=Email("bob@example.com"),
        password_hash=hash_password("Sup3rS3cret!"),
        is_active=False,
        last_login_at=None,
    )


class FakeAdminUserRepository:
    """In-memory AdminUserRepository implementation for tests."""

    def __init__(self) -> None:
        self._by_email: dict[str, AdminUser] = {}
        self._last_login_calls: list[tuple[UserId, Timestamp]] = []

    def seed(self, user: AdminUser) -> None:
        self._by_email[str(user.email)] = user

    async def find_by_email(self, email: Email) -> AdminUser | None:
        return self._by_email.get(str(email))

    async def update_last_login(self, user_id: UserId, at: Timestamp) -> None:
        self._last_login_calls.append((user_id, at))
        for key, existing in self._by_email.items():
            if existing.id == user_id:
                self._by_email[key] = AdminUser(
                    id=existing.id,
                    email=existing.email,
                    password_hash=existing.password_hash,
                    is_active=existing.is_active,
                    last_login_at=at,
                )
                return

    @property
    def last_login_calls(self) -> list[tuple[UserId, Timestamp]]:
        return list(self._last_login_calls)


class FakeRefreshTokenStore:
    """In-memory RefreshTokenStore implementation for tests."""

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

    def all_tokens(self) -> dict[str, dict[str, Any]]:
        return dict(self._tokens)


class FakeAuditLog:
    """In-memory AuditLog implementation for tests."""

    def __init__(self) -> None:
        self.entries: list[AuditEntry] = []

    async def append(self, entry: AuditEntry) -> None:
        self.entries.append(entry)


@pytest.fixture
def fake_user_repo() -> FakeAdminUserRepository:
    return FakeAdminUserRepository()


@pytest.fixture
def fake_token_store() -> FakeRefreshTokenStore:
    return FakeRefreshTokenStore()


@pytest.fixture
def fake_audit_log() -> FakeAuditLog:
    return FakeAuditLog()
