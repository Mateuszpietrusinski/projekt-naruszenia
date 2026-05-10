"""Integration tests for auth driven adapters using mocked async sessions.

These tests verify the SQL operations the adapters issue against the
async SQLAlchemy session API. A real-Postgres variant belongs in CI's
integration job and is intentionally out of scope here — the directive
allowed mocked-session integration tests.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from naruszenia.kernel.shared_kernel.types import Email, Timestamp, UserId
from naruszenia.slices.auth.adapters.driven.sqlalchemy_admin_user_repository import (
    SqlalchemyAdminUserRepository,
)
from naruszenia.slices.auth.adapters.driven.sqlalchemy_refresh_token_store import (
    SqlalchemyRefreshTokenStore,
)

pytestmark = pytest.mark.integration


def _row_mapping(**fields: Any) -> MagicMock:
    mapping = MagicMock()
    mapping.one_or_none.return_value = fields if fields else None
    return mapping


@pytest.fixture
def session() -> AsyncMock:
    return AsyncMock()


async def test_find_by_email_returns_none_when_missing(session: AsyncMock) -> None:
    result_mock = MagicMock()
    result_mock.mappings.return_value = _row_mapping()
    session.execute.return_value = result_mock

    repo = SqlalchemyAdminUserRepository(session=session)
    user = await repo.find_by_email(Email("nobody@example.com"))

    assert user is None
    assert session.execute.await_count == 1


async def test_find_by_email_maps_row_to_entity(session: AsyncMock) -> None:
    uid = uuid.uuid4()
    result_mock = MagicMock()
    result_mock.mappings.return_value = _row_mapping(
        id=uid,
        email="alice@example.com",
        password_hash="$2b$12$abc",
        is_active=True,
        last_login_at=None,
    )
    session.execute.return_value = result_mock

    repo = SqlalchemyAdminUserRepository(session=session)
    user = await repo.find_by_email(Email("alice@example.com"))

    assert user is not None
    assert user.id == UserId(uid)
    assert str(user.email) == "alice@example.com"
    assert user.is_active is True


async def test_update_last_login_issues_update(session: AsyncMock) -> None:
    repo = SqlalchemyAdminUserRepository(session=session)
    uid = UserId(uuid.uuid4())
    when = Timestamp(datetime.now(tz=UTC))
    await repo.update_last_login(uid, when)
    assert session.execute.await_count == 1


async def test_refresh_store_add_executes_insert(session: AsyncMock) -> None:
    store = SqlalchemyRefreshTokenStore(session=session)
    await store.add(
        token_id="abc",
        user_id=UserId(uuid.uuid4()),
        expires_at=Timestamp(datetime.now(tz=UTC) + timedelta(days=7)),
    )
    assert session.execute.await_count == 1


async def test_refresh_store_is_active_returns_true_when_row_found(
    session: AsyncMock,
) -> None:
    result_mock = MagicMock()
    result_mock.first.return_value = ("token-id",)
    session.execute.return_value = result_mock

    store = SqlalchemyRefreshTokenStore(session=session)
    assert await store.is_active("token-id") is True


async def test_refresh_store_is_active_returns_false_when_no_row(
    session: AsyncMock,
) -> None:
    result_mock = MagicMock()
    result_mock.first.return_value = None
    session.execute.return_value = result_mock

    store = SqlalchemyRefreshTokenStore(session=session)
    assert await store.is_active("missing") is False


async def test_refresh_store_revoke_issues_update(session: AsyncMock) -> None:
    store = SqlalchemyRefreshTokenStore(session=session)
    await store.revoke("token-id")
    assert session.execute.await_count == 1
