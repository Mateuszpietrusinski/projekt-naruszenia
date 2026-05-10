"""Unit tests for ``make_logout`` against fake adapters."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta

import pytest

from naruszenia.kernel.observability.audit_event import AuditEventType
from naruszenia.kernel.security.tokens import JwtConfig, JwtIssuer
from naruszenia.kernel.shared_kernel.types import Timestamp, UserId
from naruszenia.slices.auth.application.use_cases.logout import make_logout
from tests.slices.auth.conftest import FakeAuditLog, FakeRefreshTokenStore


@pytest.fixture
def logout_use_case(
    fake_token_store: FakeRefreshTokenStore,
    fake_audit_log: FakeAuditLog,
    jwt_config: JwtConfig,
):  # type: ignore[no-untyped-def]
    return make_logout(
        token_store=fake_token_store,
        audit_log=fake_audit_log,
        jwt_config=jwt_config,
    )


async def test_logout_happy_path_revokes_and_logs(
    fake_token_store: FakeRefreshTokenStore,
    fake_audit_log: FakeAuditLog,
    jwt_issuer: JwtIssuer,
    alice_id: UserId,
    logout_use_case,
) -> None:
    refresh = jwt_issuer.issue_refresh(subject=str(alice_id))
    token_id = hashlib.sha256(refresh.encode("utf-8")).hexdigest()
    await fake_token_store.add(
        token_id=token_id,
        user_id=alice_id,
        expires_at=Timestamp(datetime.now(tz=UTC) + timedelta(days=7)),
    )

    result = await logout_use_case(refresh_token=refresh)

    assert result is None
    assert not await fake_token_store.is_active(token_id)
    assert len(fake_audit_log.entries) == 1
    assert fake_audit_log.entries[0].event_type == AuditEventType.ADMIN_LOGOUT


async def test_logout_with_empty_string_is_noop(
    fake_audit_log: FakeAuditLog,
    logout_use_case,
) -> None:
    result = await logout_use_case(refresh_token="")
    assert result is None
    assert fake_audit_log.entries == []


async def test_logout_with_malformed_token_is_silent(
    fake_audit_log: FakeAuditLog,
    logout_use_case,
) -> None:
    result = await logout_use_case(refresh_token="not-a-jwt")
    assert result is None
    assert fake_audit_log.entries == []


async def test_logout_with_expired_token_is_silent(
    fake_audit_log: FakeAuditLog,
    jwt_config: JwtConfig,
) -> None:
    expired_cfg = JwtConfig(
        secret=jwt_config.secret,
        access_ttl_minutes=15,
        refresh_ttl_days=-1,
    )
    expired_issuer = JwtIssuer(config=expired_cfg)
    expired_refresh = expired_issuer.issue_refresh(subject="x")

    use_case = make_logout(
        token_store=FakeRefreshTokenStore(),
        audit_log=FakeAuditLog(),
        jwt_config=expired_cfg,
    )
    result = await use_case(refresh_token=expired_refresh)
    assert result is None


async def test_logout_double_call_is_idempotent(
    fake_token_store: FakeRefreshTokenStore,
    jwt_issuer: JwtIssuer,
    alice_id: UserId,
    logout_use_case,
) -> None:
    refresh = jwt_issuer.issue_refresh(subject=str(alice_id))
    token_id = hashlib.sha256(refresh.encode("utf-8")).hexdigest()
    await fake_token_store.add(
        token_id=token_id,
        user_id=alice_id,
        expires_at=Timestamp(datetime.now(tz=UTC) + timedelta(days=7)),
    )
    await logout_use_case(refresh_token=refresh)
    await logout_use_case(refresh_token=refresh)  # idempotent

    assert not await fake_token_store.is_active(token_id)
