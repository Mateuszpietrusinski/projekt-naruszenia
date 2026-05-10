"""Domain entities for the auth slice."""

from __future__ import annotations

from dataclasses import dataclass

from naruszenia.kernel.shared_kernel.types import Email, Timestamp, UserId


@dataclass(frozen=True)
class AdminUser:
    """Identity snapshot of the portal administrator / IOD.

    Immutable value pulled from the repository and discarded after the
    request. Mutations (e.g. updating ``last_login_at``) are expressed as
    explicit repository calls — never mutations on the entity itself.

    ``is_active`` lets the operator disable an account without deleting it,
    preserving the audit-trail integrity required by Art. 33 (5) RODO.
    """

    id: UserId
    email: Email
    password_hash: str
    is_active: bool
    last_login_at: Timestamp | None
