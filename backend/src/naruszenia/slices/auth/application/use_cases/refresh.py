"""``make_refresh_access_token`` — factory for the RefreshAccessToken use case."""

from __future__ import annotations

import hashlib

import jwt as pyjwt

from naruszenia.kernel.observability.audit_event import AuditEntry, AuditLog
from naruszenia.kernel.security.tokens import JwtConfig, JwtIssuer, decode_refresh
from naruszenia.slices.auth.application.ports.driven import RefreshTokenStore
from naruszenia.slices.auth.application.ports.driving import RefreshAccessToken
from naruszenia.slices.auth.domain.events import LOGIN_FAILURE
from naruszenia.slices.auth.domain.exceptions import InvalidRefreshTokenError
from naruszenia.slices.auth.domain.value_objects import LoginResult


def make_refresh_access_token(
    *,
    token_store: RefreshTokenStore,
    audit_log: AuditLog,
    jwt_issuer: JwtIssuer,
    jwt_config: JwtConfig,
    access_ttl_seconds: int,
) -> RefreshAccessToken:
    """Return a :class:`RefreshAccessToken` callable.

    The returned async callable validates the refresh token's signature,
    expiry, and ``"type": "refresh"`` claim, then checks the token has not
    been revoked via the :class:`RefreshTokenStore`. On success it issues
    a new access token. On failure it writes a ``LOGIN_FAILURE`` audit
    event (the kernel's closed enum has no ``REFRESH_FAILURE`` constant —
    we re-use ``ADMIN_LOGIN_FAILED`` aliased as ``LOGIN_FAILURE`` for the
    same forensic-logging purpose). The refresh token itself is NOT rotated.

    Args:
        token_store: Active refresh-token registry consulted via
            :meth:`RefreshTokenStore.is_active`.
        audit_log: Kernel audit-log port. Receives a ``LOGIN_FAILURE`` entry
            on every failed refresh attempt.
        jwt_issuer: Kernel JWT issuer used to mint the new access token.
        jwt_config: JWT verification config — must match the issuer's.
        access_ttl_seconds: Lifetime of the new access token, echoed back
            as ``LoginResult.expires_in``.

    Returns:
        An async callable conforming to :class:`RefreshAccessToken`.
    """

    async def _record_failure(reason: str) -> None:
        await audit_log.append(
            AuditEntry(
                event_type=LOGIN_FAILURE,
                actor_id=None,
                payload={"flow": "refresh", "reason": reason},
            )
        )

    async def refresh_access_token(*, refresh_token: str) -> LoginResult:
        """Validate ``refresh_token`` and return a new access token."""
        try:
            claims = decode_refresh(refresh_token, jwt_config)
        except pyjwt.PyJWTError as exc:
            await _record_failure("invalid_or_expired_token")
            raise InvalidRefreshTokenError("Invalid or expired refresh token") from exc

        token_id = hashlib.sha256(refresh_token.encode("utf-8")).hexdigest()
        if not await token_store.is_active(token_id):
            await _record_failure("revoked_token")
            raise InvalidRefreshTokenError("Refresh token has been revoked")

        new_access = jwt_issuer.issue_access(subject=claims.sub)

        return LoginResult(
            access_token=new_access,
            refresh_token=refresh_token,
            expires_in=access_ttl_seconds,
        )

    return refresh_access_token
