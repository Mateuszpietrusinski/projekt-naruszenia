"""Driven Protocols — what the auth slice asks for from infrastructure."""

from __future__ import annotations

from typing import Protocol

from naruszenia.kernel.shared_kernel.types import Email, Timestamp, UserId
from naruszenia.slices.auth.domain.entities import AdminUser


class AdminUserRepository(Protocol):
    """Read + targeted-update access to admin user records.

    Only the operations this slice needs are declared (Interface Segregation).
    The auth slice never enumerates admins, never deletes them, never bulk-
    updates them — those operations belong to a separate ops/admin slice.
    """

    async def find_by_email(self, email: Email) -> AdminUser | None:
        """Return the admin whose ``email`` matches, or ``None``."""
        ...

    async def update_last_login(self, user_id: UserId, at: Timestamp) -> None:
        """Persist the ``last_login_at`` timestamp for ``user_id``."""
        ...


class RefreshTokenStore(Protocol):
    """Active refresh-token registry — enables immediate revocation on logout.

    Rationale: JWT refresh tokens are stateless by design. Without this store
    a stolen refresh cookie would remain valid until natural expiry (7 days)
    even after the legitimate user clicks logout. The store closes that
    window to a single request round-trip.

    ``token_id`` is an opaque string handle for a token; in this slice's
    SQLAlchemy adapter it is the SHA-256 hex digest of the refresh JWT.
    """

    async def add(
        self,
        token_id: str,
        user_id: UserId,
        expires_at: Timestamp,
    ) -> None:
        """Register a newly issued refresh token as active."""
        ...

    async def is_active(self, token_id: str) -> bool:
        """Return True iff the token row exists, is not revoked, not expired."""
        ...

    async def revoke(self, token_id: str) -> None:
        """Mark the token revoked (soft-delete via ``revoked_at``).

        Idempotent: re-revoking an already-revoked or missing token is a no-op.
        """
        ...
