"""Unit tests for ``make_login`` against fake adapters."""

from __future__ import annotations

import pytest

from naruszenia.kernel.observability.audit_event import AuditEventType
from naruszenia.kernel.security.tokens import JwtIssuer
from naruszenia.slices.auth.application.use_cases.login import make_login
from naruszenia.slices.auth.domain.entities import AdminUser
from naruszenia.slices.auth.domain.exceptions import (
    AccountInactiveError,
    InvalidCredentialsError,
)
from tests.slices.auth.conftest import (
    FakeAdminUserRepository,
    FakeAuditLog,
    FakeRefreshTokenStore,
)


@pytest.fixture
def login_use_case(
    fake_user_repo: FakeAdminUserRepository,
    fake_token_store: FakeRefreshTokenStore,
    fake_audit_log: FakeAuditLog,
    jwt_issuer: JwtIssuer,
):  # type: ignore[no-untyped-def]
    return make_login(
        user_repo=fake_user_repo,
        token_store=fake_token_store,
        audit_log=fake_audit_log,
        jwt_issuer=jwt_issuer,
        access_ttl_seconds=900,
    )


async def test_successful_login_returns_tokens_and_logs_success(
    fake_user_repo: FakeAdminUserRepository,
    fake_token_store: FakeRefreshTokenStore,
    fake_audit_log: FakeAuditLog,
    alice: AdminUser,
    login_use_case,
) -> None:
    fake_user_repo.seed(alice)

    result = await login_use_case(email="alice@example.com", password="Sup3rS3cret!")

    assert result.access_token
    assert result.refresh_token
    assert result.expires_in == 900
    assert len(fake_audit_log.entries) == 1
    assert fake_audit_log.entries[0].event_type == AuditEventType.ADMIN_LOGIN
    assert fake_audit_log.entries[0].actor_id == alice.id
    assert len(fake_user_repo.last_login_calls) == 1
    assert fake_user_repo.last_login_calls[0][0] == alice.id
    assert len(fake_token_store.all_tokens()) == 1


async def test_wrong_password_raises_invalid_credentials_and_logs_failure(
    fake_user_repo: FakeAdminUserRepository,
    fake_audit_log: FakeAuditLog,
    alice: AdminUser,
    login_use_case,
) -> None:
    fake_user_repo.seed(alice)

    with pytest.raises(InvalidCredentialsError):
        await login_use_case(email="alice@example.com", password="wrong")

    assert len(fake_audit_log.entries) == 1
    assert fake_audit_log.entries[0].event_type == AuditEventType.ADMIN_LOGIN_FAILED
    assert fake_user_repo.last_login_calls == []


async def test_unknown_email_raises_same_invalid_credentials(
    fake_audit_log: FakeAuditLog,
    login_use_case,
) -> None:
    with pytest.raises(InvalidCredentialsError):
        await login_use_case(email="nobody@example.com", password="anything")

    assert len(fake_audit_log.entries) == 1
    assert fake_audit_log.entries[0].event_type == AuditEventType.ADMIN_LOGIN_FAILED
    assert fake_audit_log.entries[0].actor_id is None


async def test_inactive_account_raises_account_inactive(
    fake_user_repo: FakeAdminUserRepository,
    fake_audit_log: FakeAuditLog,
    bob_inactive: AdminUser,
    login_use_case,
) -> None:
    fake_user_repo.seed(bob_inactive)

    with pytest.raises(AccountInactiveError):
        await login_use_case(email="bob@example.com", password="Sup3rS3cret!")

    # No LOGIN_SUCCESS — only LOGIN_FAILURE with reason=account_inactive
    success_entries = [
        e for e in fake_audit_log.entries if e.event_type == AuditEventType.ADMIN_LOGIN
    ]
    assert success_entries == []


async def test_unknown_email_still_runs_bcrypt_timing_resistance(
    fake_user_repo: FakeAdminUserRepository,
    login_use_case,
) -> None:
    """Ensure verify_password is invoked on the unknown-email path.

    We can't measure exact timing here, but we can confirm the use case
    does not short-circuit before bcrypt — by patching verify_password and
    checking it gets called even when user is None.
    """
    import naruszenia.slices.auth.application.use_cases.login as login_mod

    calls: list[tuple[str, str]] = []
    original = login_mod.verify_password

    def spy(plain: str, hashed: str) -> bool:
        calls.append((plain, hashed))
        return original(plain, hashed)

    login_mod.verify_password = spy  # type: ignore[assignment]
    try:
        with pytest.raises(InvalidCredentialsError):
            await login_use_case(email="ghost@example.com", password="any")
        assert len(calls) == 1
        # the dummy hash is used when user is None
        assert calls[0][1].startswith("$2b$")
    finally:
        login_mod.verify_password = original  # type: ignore[assignment]
