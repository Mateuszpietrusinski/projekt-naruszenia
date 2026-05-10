"""Unit tests for ``make_refresh_access_token`` against fake adapters."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta

import pytest

from naruszenia.kernel.security.tokens import JwtConfig, JwtIssuer
from naruszenia.kernel.shared_kernel.types import Timestamp, UserId
from naruszenia.slices.auth.application.use_cases.refresh import (
    make_refresh_access_token,
)
from naruszenia.slices.auth.domain.exceptions import InvalidRefreshTokenError
from tests.slices.auth.conftest import FakeAuditLog, FakeRefreshTokenStore


@pytest.fixture
def refresh_use_case(
    fake_token_store: FakeRefreshTokenStore,
    fake_audit_log: FakeAuditLog,
    jwt_issuer: JwtIssuer,
    jwt_config: JwtConfig,
):  # type: ignore[no-untyped-def]
    return make_refresh_access_token(
        token_store=fake_token_store,
        audit_log=fake_audit_log,
        jwt_issuer=jwt_issuer,
        jwt_config=jwt_config,
        access_ttl_seconds=900,
    )


async def _seed_active_token(
    store: FakeRefreshTokenStore,
    jwt_issuer: JwtIssuer,
    alice_id: UserId,
) -> str:
    refresh = jwt_issuer.issue_refresh(subject=str(alice_id))
    token_id = hashlib.sha256(refresh.encode("utf-8")).hexdigest()
    await store.add(
        token_id=token_id,
        user_id=alice_id,
        expires_at=Timestamp(datetime.now(tz=UTC) + timedelta(days=7)),
    )
    return refresh


async def test_refresh_happy_path_returns_new_access_token(
    fake_token_store: FakeRefreshTokenStore,
    jwt_issuer: JwtIssuer,
    alice_id: UserId,
    refresh_use_case,
) -> None:
    refresh = await _seed_active_token(fake_token_store, jwt_issuer, alice_id)

    result = await refresh_use_case(refresh_token=refresh)

    assert result.access_token
    assert result.refresh_token == refresh
    assert result.expires_in == 900


async def test_refresh_with_malformed_token_raises(refresh_use_case) -> None:
    with pytest.raises(InvalidRefreshTokenError):
        await refresh_use_case(refresh_token="not-a-jwt")


async def test_refresh_with_expired_token_raises(jwt_config: JwtConfig) -> None:
    expired_cfg = JwtConfig(
        secret=jwt_config.secret,
        access_ttl_minutes=15,
        refresh_ttl_days=-1,
    )
    expired_issuer = JwtIssuer(config=expired_cfg)
    refresh = expired_issuer.issue_refresh(subject="some-id")

    use_case = make_refresh_access_token(
        token_store=FakeRefreshTokenStore(),
        audit_log=FakeAuditLog(),
        jwt_issuer=expired_issuer,
        jwt_config=expired_cfg,
        access_ttl_seconds=900,
    )
    with pytest.raises(InvalidRefreshTokenError):
        await use_case(refresh_token=refresh)


async def test_refresh_with_revoked_token_raises(
    fake_token_store: FakeRefreshTokenStore,
    jwt_issuer: JwtIssuer,
    alice_id: UserId,
    refresh_use_case,
) -> None:
    refresh = await _seed_active_token(fake_token_store, jwt_issuer, alice_id)
    token_id = hashlib.sha256(refresh.encode("utf-8")).hexdigest()
    await fake_token_store.revoke(token_id)

    with pytest.raises(InvalidRefreshTokenError):
        await refresh_use_case(refresh_token=refresh)


async def test_refresh_with_access_token_raises(
    jwt_issuer: JwtIssuer,
    alice_id: UserId,
    refresh_use_case,
) -> None:
    """An access token must NOT decode via decode_refresh (type-claim guard)."""
    access = jwt_issuer.issue_access(subject=str(alice_id))
    with pytest.raises(InvalidRefreshTokenError):
        await refresh_use_case(refresh_token=access)
