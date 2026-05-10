"""``make_logout`` — factory for the Logout use case."""

from __future__ import annotations

import hashlib

import jwt as pyjwt

from naruszenia.kernel.observability.audit_event import AuditEntry, AuditLog
from naruszenia.kernel.security.tokens import JwtConfig, decode_refresh
from naruszenia.slices.auth.application.ports.driven import RefreshTokenStore
from naruszenia.slices.auth.application.ports.driving import Logout
from naruszenia.slices.auth.domain.events import LOGOUT


def make_logout(
    *,
    token_store: RefreshTokenStore,
    audit_log: AuditLog,
    jwt_config: JwtConfig,
) -> Logout:
    """Return a :class:`Logout` callable.

    The returned async callable is idempotent: empty / expired / malformed
    refresh tokens cause a silent return. Valid tokens are revoked in
    :class:`RefreshTokenStore` and a ``LOGOUT`` audit event is written.
    The HTTP adapter unconditionally clears the cookie regardless of the
    inner outcome.

    Args:
        token_store: Active refresh-token registry; receives
            :meth:`RefreshTokenStore.revoke`.
        audit_log: Kernel audit-log port. Receives a ``LOGOUT`` entry only
            when the subject can be extracted from the token.
        jwt_config: JWT verification config — must match the issuer's.

    Returns:
        An async callable conforming to :class:`Logout`. Never raises.
    """

    async def logout(*, refresh_token: str) -> None:
        """Revoke ``refresh_token`` and log the logout (best effort)."""
        if not refresh_token:
            return

        try:
            claims = decode_refresh(refresh_token, jwt_config)
        except pyjwt.PyJWTError:
            return

        token_id = hashlib.sha256(refresh_token.encode("utf-8")).hexdigest()
        await token_store.revoke(token_id)

        await audit_log.append(
            AuditEntry(
                event_type=LOGOUT,
                actor_id=None,
                payload={"sub": claims.sub},
            )
        )

    return logout
