"""``make_login`` — factory for the admin Login use case."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta

from naruszenia.kernel.observability.audit_event import AuditEntry, AuditLog
from naruszenia.kernel.security.passwords import verify_password
from naruszenia.kernel.security.tokens import JwtIssuer
from naruszenia.kernel.shared_kernel.types import Email, Timestamp
from naruszenia.slices.auth.application.ports.driven import (
    AdminUserRepository,
    RefreshTokenStore,
)
from naruszenia.slices.auth.application.ports.driving import Login
from naruszenia.slices.auth.domain.events import LOGIN_FAILURE, LOGIN_SUCCESS
from naruszenia.slices.auth.domain.exceptions import (
    AccountInactiveError,
    InvalidCredentialsError,
)
from naruszenia.slices.auth.domain.value_objects import LoginResult

# A real bcrypt hash of a random password. Used as the verify_password input
# whenever the email is unknown so that the bcrypt cost is always paid —
# without this, the unknown-email path returns ~instantly and the wrong-
# password path takes ~80 ms, enabling timing-based email enumeration.
_DUMMY_BCRYPT_HASH = "$2b$12$CwTycUXWue0Thq9StjUM0uJ8.4qP6kxtBQqVnKtPMlV.RKM/iTwBu"


def make_login(
    *,
    user_repo: AdminUserRepository,
    token_store: RefreshTokenStore,
    audit_log: AuditLog,
    jwt_issuer: JwtIssuer,
    access_ttl_seconds: int,
) -> Login:
    """Return a :class:`Login` callable composed from the supplied adapters.

    The returned async callable encapsulates the full login flow: constant-
    time credential verification (bcrypt is always run, even when the email
    is unknown), token issuance, refresh-token registration, last-login
    update, and audit logging. Both success and failure paths write an audit
    event to preserve forensic evidence of credential-stuffing attempts
    (Art. 33 (5) RODO + OWASP A09).

    Args:
        user_repo: Adapter that loads :class:`AdminUser` by email and
            updates ``last_login_at``.
        token_store: Active refresh-token registry. Receives a new entry
            on every successful login so logout can revoke it later.
        audit_log: Kernel audit-log port. Receives one entry per call,
            success or failure.
        jwt_issuer: Kernel JWT issuer holding access/refresh TTL config.
        access_ttl_seconds: Lifetime of the issued access token in seconds,
            echoed back to the frontend as ``LoginResult.expires_in``.

    Returns:
        An async callable conforming to the :class:`Login` Protocol.
    """

    async def login(*, email: str, password: str) -> LoginResult:
        """Verify credentials and return tokens; raise on failure."""
        user = await user_repo.find_by_email(Email(email))

        hash_to_check = user.password_hash if user is not None else _DUMMY_BCRYPT_HASH
        password_ok = verify_password(password, hash_to_check)

        if user is None or not password_ok:
            await audit_log.append(
                AuditEntry(
                    event_type=LOGIN_FAILURE,
                    actor_id=user.id if user is not None else None,
                    payload={"email": email},
                )
            )
            raise InvalidCredentialsError

        if not user.is_active:
            await audit_log.append(
                AuditEntry(
                    event_type=LOGIN_FAILURE,
                    actor_id=user.id,
                    payload={"email": email, "reason": "account_inactive"},
                )
            )
            raise AccountInactiveError

        access_token = jwt_issuer.issue_access(subject=str(user.id))
        refresh_token = jwt_issuer.issue_refresh(subject=str(user.id))
        token_id = hashlib.sha256(refresh_token.encode("utf-8")).hexdigest()

        now_raw = datetime.now(tz=UTC)
        expires_at = Timestamp(now_raw + timedelta(days=jwt_issuer.config.refresh_ttl_days))
        now = Timestamp(now_raw)

        await token_store.add(
            token_id=token_id,
            user_id=user.id,
            expires_at=expires_at,
        )
        await user_repo.update_last_login(user_id=user.id, at=now)
        await audit_log.append(
            AuditEntry(
                event_type=LOGIN_SUCCESS,
                actor_id=user.id,
                payload={"email": email},
            )
        )

        return LoginResult(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=access_ttl_seconds,
        )

    return login
