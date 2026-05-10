# Design: slice-auth

## Hexagonal layer overview

```
adapters/driving/http_auth.py        ← FastAPI router (HTTP boundary)
        │  calls driving Protocols
        ▼
application/ports/driving.py         ← Login / RefreshAccessToken / Logout Protocols
application/use_cases/*.py           ← make_login / make_refresh_access_token / make_logout
        │  calls driven Protocols
        ▼
application/ports/driven.py          ← AdminUserRepository / RefreshTokenStore / AuditLog
        │  implemented by
        ▼
adapters/driven/sqlalchemy_*.py      ← concrete SQLAlchemy 2 (async) adapters
        │  reads from
        ▼
domain/entities.py                   ← AdminUser (pure, no I/O)
domain/value_objects.py              ← LoginResult (pure, no I/O)
domain/exceptions.py                 ← InvalidCredentialsError / AccountInactiveError / TokenError
```

Kernel imports allowed from this slice:

- `naruszenia.kernel.security.tokens` — `JwtIssuer`, `JwtConfig`, `decode_access`, `decode_refresh`
- `naruszenia.kernel.security.passwords` — `verify_password`
- `naruszenia.kernel.security.rate_limiter` — `RateLimiter` Protocol (wired in composition root)
- `naruszenia.kernel.observability.audit_event` — `AuditLog` Protocol, `AuditEntry`, `AuditEventType`
- `naruszenia.kernel.shared_kernel.types` — `UserId`, `Email`, `Timestamp`
- `naruszenia.kernel.persistence.base_metadata` — `metadata` (for ORM table definitions)

---

## Domain

### `AdminUser` — `domain/entities.py`

```python
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from naruszenia.kernel.shared_kernel.types import Email, Timestamp, UserId


@dataclass(frozen=True)
class AdminUser:
    """The identity of the portal administrator / IOD.

    Immutable value snapshot — fetched from the repository and discarded after
    the request. Mutations (e.g. updating ``last_login_at``) are expressed as
    explicit repository calls, not as mutations on this object.

    ``is_active`` allows the operator to disable an admin account without
    deleting it (preserves audit trail integrity).
    """

    id: UserId
    email: Email
    password_hash: str
    is_active: bool
    last_login_at: Timestamp | None
```

### `LoginResult` — `domain/value_objects.py`

```python
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LoginResult:
    """Output of a successful login or token-refresh operation.

    ``access_token`` is returned in the JSON response body (stored in memory
    by the frontend). ``refresh_token`` is written to an httpOnly cookie by the
    HTTP adapter — it is never included in a JSON response body.
    ``expires_in`` is the access-token lifetime in seconds, so the frontend
    can schedule a proactive refresh.
    """

    access_token: str
    refresh_token: str
    expires_in: int
```

### `Credentials` — NOT a domain object

`Credentials` lives at the HTTP boundary as a Pydantic `BaseModel` in
`adapters/driving/http_auth.py`. It is not imported by the domain or
application layer. The use case receives `email: Email` and `password: str`
as plain arguments — no Pydantic dependency bleeds into the application core.

### `domain/exceptions.py`

```python
from __future__ import annotations


class InvalidCredentialsError(Exception):
    """Raised when email is unknown or password does not match.

    A single exception type is used for both cases intentionally — callers
    must return HTTP 401 with identical body and timing regardless of which
    condition triggered the failure (timing-attack resistance, PRD-024).
    """


class AccountInactiveError(Exception):
    """Raised when the admin account exists but ``is_active`` is False."""


class TokenError(Exception):
    """Raised when a refresh token is expired, revoked, or malformed."""
```

### `domain/events.py`

```python
from __future__ import annotations

from enum import StrEnum


class AuthAuditEventType(StrEnum):
    """Event types written to the audit log by the auth slice.

    These extend the kernel-level ``AuditEventType`` with auth-specific values.
    The slice owns these string constants; the kernel ``AuditLog`` port accepts
    any string — there is no coupling.
    """

    LOGIN_SUCCESS = "LOGIN_SUCCESS"
    LOGIN_FAILURE = "LOGIN_FAILURE"
    LOGOUT = "LOGOUT"
```

---

## Application

### Driving ports — `application/ports/driving.py`

```python
from __future__ import annotations

from typing import Protocol

from naruszenia.slices.auth.domain.value_objects import LoginResult


class Login(Protocol):
    """Driving port: verify credentials and issue tokens.

    Raises:
        InvalidCredentialsError: email unknown or password wrong.
        AccountInactiveError: account is disabled.
    """

    def __call__(self, *, email: str, password: str) -> LoginResult: ...


class RefreshAccessToken(Protocol):
    """Driving port: exchange a valid refresh token for a new access token.

    The refresh cookie value is passed verbatim; the use case decodes it and
    validates its claims and revocation status.

    Raises:
        TokenError: token is expired, revoked, or malformed.
    """

    def __call__(self, *, refresh_token: str) -> LoginResult: ...


class Logout(Protocol):
    """Driving port: revoke the refresh token and write a LOGOUT audit event.

    Idempotent — if the token is already revoked or the string is empty,
    returns without error. The HTTP adapter always clears the cookie regardless.
    """

    def __call__(self, *, refresh_token: str) -> None: ...
```

### Driven ports — `application/ports/driven.py`

```python
from __future__ import annotations

from typing import Protocol

from naruszenia.kernel.shared_kernel.types import Email, Timestamp, UserId
from naruszenia.slices.auth.domain.entities import AdminUser


class AdminUserRepository(Protocol):
    """Driven port: read access to admin user records.

    Only the methods this slice needs are declared — Interface Segregation.
    """

    async def find_by_email(self, email: Email) -> AdminUser | None:
        """Return the admin whose ``email`` matches, or ``None``."""
        ...

    async def update_last_login(self, user_id: UserId, at: Timestamp) -> None:
        """Persist the ``last_login_at`` timestamp for ``user_id``."""
        ...


class RefreshTokenStore(Protocol):
    """Driven port: active refresh-token registry.

    Logout requires immediate revocability of refresh tokens. JWT is otherwise
    stateless — without this store a stolen refresh token would remain valid
    until it naturally expires (7 days). See decision log entry 5.
    """

    async def add(
        self, token_id: str, user_id: UserId, expires_at: Timestamp
    ) -> None:
        """Register a newly issued refresh token as active."""
        ...

    async def is_active(self, token_id: str) -> bool:
        """Return True iff the token exists and has not been revoked."""
        ...

    async def revoke(self, token_id: str) -> None:
        """Mark the token as revoked (soft-delete via ``revoked_at``)."""
        ...
```

### Use cases

All use cases are **factory functions** that return a callable. The callable
captures its dependencies via closure — no inheritance, no base class.

#### `make_login` — `application/use_cases/login.py`

```python
from __future__ import annotations

import uuid
from datetime import UTC, datetime

from naruszenia.kernel.observability.audit_event import AuditEntry, AuditLog
from naruszenia.kernel.security.passwords import verify_password
from naruszenia.kernel.security.tokens import JwtIssuer
from naruszenia.kernel.shared_kernel.types import Email, Timestamp
from naruszenia.slices.auth.application.ports.driven import (
    AdminUserRepository,
    RefreshTokenStore,
)
from naruszenia.slices.auth.domain.events import AuthAuditEventType
from naruszenia.slices.auth.domain.exceptions import (
    AccountInactiveError,
    InvalidCredentialsError,
)
from naruszenia.slices.auth.domain.value_objects import LoginResult


def make_login(
    *,
    user_repo: AdminUserRepository,
    token_store: RefreshTokenStore,
    audit_log: AuditLog,
    jwt_issuer: JwtIssuer,
    access_ttl_seconds: int,
) -> "LoginCallable":
    """Return a Login callable composed from the supplied driven adapters.

    The returned callable encapsulates the full login flow: credential
    verification, token issuance, refresh-token registration, last-login
    update, and audit logging. Both success and failure paths write an
    audit event to preserve forensic evidence of credential-stuffing attempts.
    """

    async def login(*, email: str, password: str) -> LoginResult:
        user = await user_repo.find_by_email(Email(email))

        # Always run bcrypt even when user is None — constant-time response.
        dummy_hash = "$2b$12$invalid.hash.for.timing.resistance.padding.xxxxx"
        hash_to_check = user.password_hash if user is not None else dummy_hash
        password_ok = verify_password(password, hash_to_check)

        if user is None or not password_ok:
            await audit_log.record(
                AuditEntry(
                    event_type=AuthAuditEventType.LOGIN_FAILURE,
                    actor_id=None,
                    payload={"email": email},
                )
            )
            raise InvalidCredentialsError

        if not user.is_active:
            raise AccountInactiveError

        access_token = jwt_issuer.issue_access(subject=str(user.id))
        refresh_token = jwt_issuer.issue_refresh(subject=str(user.id))
        token_id = str(uuid.uuid4())

        now = Timestamp(datetime.now(tz=UTC))
        # Expiry from JwtConfig embedded in issuer — compute from refresh TTL.
        from datetime import timedelta

        expires_at = Timestamp(
            datetime.now(tz=UTC)
            + timedelta(days=jwt_issuer.config.refresh_ttl_days)
        )

        await token_store.add(
            token_id=token_id, user_id=user.id, expires_at=expires_at
        )
        await user_repo.update_last_login(user_id=user.id, at=now)
        await audit_log.record(
            AuditEntry(
                event_type=AuthAuditEventType.LOGIN_SUCCESS,
                actor_id=user.id,
                payload={"email": email},
            )
        )

        return LoginResult(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=access_ttl_seconds,
        )

    return login  # type: ignore[return-value]
```

> Implementation note: `token_id` is not embedded in the JWT in the scaffold
> above for brevity. The full implementation must embed `jti` (JWT ID) in the
> refresh token payload so that `RefreshTokenStore.is_active(token_id)` and
> `revoke(token_id)` can reference the correct row. The `JwtIssuer.issue_refresh`
> should be called with `claims={"jti": token_id}` in the concrete
> implementation. This aligns with `kernel-foundation`'s `decode_refresh` which
> returns `RefreshClaims` including the `jti` field.

#### `make_refresh_access_token` — `application/use_cases/refresh.py`

```python
from __future__ import annotations

from naruszenia.kernel.security.tokens import JwtConfig, JwtIssuer, decode_refresh
from naruszenia.slices.auth.application.ports.driven import RefreshTokenStore
from naruszenia.slices.auth.domain.exceptions import TokenError
from naruszenia.slices.auth.domain.value_objects import LoginResult


def make_refresh_access_token(
    *,
    token_store: RefreshTokenStore,
    jwt_issuer: JwtIssuer,
    jwt_config: JwtConfig,
    access_ttl_seconds: int,
) -> "RefreshCallable":
    """Return a RefreshAccessToken callable.

    Validates the refresh token (signature, expiry, type claim, revocation
    status) before issuing a new access token. Does not rotate the refresh
    token — the existing cookie remains valid until its natural expiry.
    """

    async def refresh_access_token(*, refresh_token: str) -> LoginResult:
        import jwt as pyjwt

        try:
            claims = decode_refresh(refresh_token, jwt_config)
        except pyjwt.PyJWTError as exc:
            raise TokenError("Invalid or expired refresh token") from exc

        token_id: str = claims.get("jti", "")
        if not token_id or not await token_store.is_active(token_id):
            raise TokenError("Refresh token has been revoked")

        subject: str = claims["sub"]
        new_access = jwt_issuer.issue_access(subject=subject)

        return LoginResult(
            access_token=new_access,
            refresh_token=refresh_token,  # unchanged
            expires_in=access_ttl_seconds,
        )

    return refresh_access_token  # type: ignore[return-value]
```

#### `make_logout` — `application/use_cases/logout.py`

```python
from __future__ import annotations

from naruszenia.kernel.observability.audit_event import AuditEntry, AuditLog
from naruszenia.kernel.security.tokens import JwtConfig, decode_refresh
from naruszenia.slices.auth.application.ports.driven import RefreshTokenStore
from naruszenia.slices.auth.domain.events import AuthAuditEventType


def make_logout(
    *,
    token_store: RefreshTokenStore,
    audit_log: AuditLog,
    jwt_config: JwtConfig,
) -> "LogoutCallable":
    """Return a Logout callable.

    Idempotent: if the refresh_token string is empty, already revoked, or
    unparseable, the call succeeds silently. The HTTP adapter clears the cookie
    regardless. A LOGOUT audit event is written only when a valid subject can
    be extracted from the token.
    """

    async def logout(*, refresh_token: str) -> None:
        import jwt as pyjwt

        if not refresh_token:
            return

        try:
            claims = decode_refresh(refresh_token, jwt_config)
        except pyjwt.PyJWTError:
            return  # expired / malformed — treat as already logged out

        token_id: str = claims.get("jti", "")
        subject: str = claims.get("sub", "")

        if token_id:
            await token_store.revoke(token_id)

        if subject:
            await audit_log.record(
                AuditEntry(
                    event_type=AuthAuditEventType.LOGOUT,
                    actor_id=None,  # UserId parsing deferred to composition
                    payload={"sub": subject},
                )
            )

    return logout  # type: ignore[return-value]
```

---

## Adapters

### Driving HTTP adapter — `adapters/driving/http_auth.py`

Three endpoints. The rate-limit decorator is applied only to the login
endpoint — `RefreshAccessToken` and `Logout` do not need it (refresh tokens
are already long-lived secrets; logout is idempotent).

```python
"""FastAPI router for admin authentication endpoints.

Provides POST /api/auth/login, /api/auth/refresh, /api/auth/logout.
Rate limiting on login is applied via the kernel RateLimiter wired in
composition.py and injected through FastAPI's dependency system.
"""
from __future__ import annotations

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from pydantic import BaseModel, EmailStr

from naruszenia.slices.auth.application.ports.driving import (
    Login,
    Logout,
    RefreshAccessToken,
)
from naruszenia.slices.auth.domain.exceptions import (
    AccountInactiveError,
    InvalidCredentialsError,
    TokenError,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])

REFRESH_COOKIE_NAME = "refresh_token"
REFRESH_COOKIE_MAX_AGE = 7 * 24 * 60 * 60  # 7 days in seconds


# --- Pydantic schemas (HTTP boundary only) ---

class CredentialsRequest(BaseModel):
    """Request body for POST /api/auth/login."""

    email: EmailStr
    password: str

    model_config = {"extra": "forbid"}


class AccessTokenResponse(BaseModel):
    """Response body for successful login and refresh."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int


# --- Endpoints ---

@router.post(
    "/login",
    response_model=AccessTokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Admin login",
    description=(
        "Verify admin credentials. On success returns an access token in the "
        "response body and sets an httpOnly SameSite=Strict refresh-token cookie. "
        "Rate-limited to 5 requests/minute/IP (PRD-018)."
    ),
)
async def login(
    body: CredentialsRequest,
    response: Response,
    login_use_case: Login = Depends(lambda: _get_login()),
) -> AccessTokenResponse:
    """Handle POST /api/auth/login."""
    try:
        result = await login_use_case(email=body.email, password=body.password)
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Nieprawidłowy adres e-mail lub hasło.",
        )
    except AccountInactiveError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Konto administratora jest nieaktywne.",
        )

    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=result.refresh_token,
        httponly=True,
        samesite="strict",
        secure=True,
        max_age=REFRESH_COOKIE_MAX_AGE,
        path="/api/auth",
    )
    return AccessTokenResponse(
        access_token=result.access_token,
        expires_in=result.expires_in,
    )


@router.post(
    "/refresh",
    response_model=AccessTokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh access token",
    description=(
        "Exchange a valid refresh-token cookie for a new access token. "
        "The refresh cookie is unchanged (no rotation in v1)."
    ),
)
async def refresh(
    refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
    refresh_use_case: RefreshAccessToken = Depends(lambda: _get_refresh()),
) -> AccessTokenResponse:
    """Handle POST /api/auth/refresh."""
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Brak tokenu odświeżającego.",
        )
    try:
        result = await refresh_use_case(refresh_token=refresh_token)
    except TokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token odświeżający wygasł lub został unieważniony.",
        )
    return AccessTokenResponse(
        access_token=result.access_token,
        expires_in=result.expires_in,
    )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Admin logout",
    description=(
        "Revoke the refresh token and clear the cookie. Idempotent — "
        "safe to call even if the cookie is absent."
    ),
)
async def logout(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
    logout_use_case: Logout = Depends(lambda: _get_logout()),
) -> None:
    """Handle POST /api/auth/logout."""
    await logout_use_case(refresh_token=refresh_token or "")
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path="/api/auth",
        httponly=True,
        samesite="strict",
        secure=True,
    )
```

> The `_get_login()`, `_get_refresh()`, `_get_logout()` stubs are replaced by
> real `Depends(...)` providers injected from `composition.py` when the router
> is mounted. The router module does NOT import from `composition.py` — the
> composition root passes the use-case instances in at startup.

### Driven SQLAlchemy adapters

#### Table definitions (within adapter modules, registered in `base_metadata`)

**`admin_user` table:**

| Column | Type | Constraints |
|---|---|---|
| `id` | `UUID` | PK, default `gen_random_uuid()` |
| `email` | `TEXT` | NOT NULL, UNIQUE |
| `password_hash` | `TEXT` | NOT NULL (bcrypt, cost ≥ 12) |
| `is_active` | `BOOLEAN` | NOT NULL, default `TRUE` |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` |
| `last_login_at` | `TIMESTAMPTZ` | nullable |

Index: `idx_admin_user_email` on `email` (unique index already implicit; explicit for query planner).

**`refresh_token` table:**

| Column | Type | Constraints |
|---|---|---|
| `id` | `TEXT` | PK (the JWT `jti` claim — UUID string) |
| `user_id` | `UUID` | NOT NULL, FK → `admin_user(id)` ON DELETE CASCADE |
| `expires_at` | `TIMESTAMPTZ` | NOT NULL |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` |
| `revoked_at` | `TIMESTAMPTZ` | nullable — NULL means active |

Index: `idx_refresh_token_user_id` on `user_id` (for user-scoped revocation queries in v2).

Soft-delete via `revoked_at`: `is_active(token_id)` returns `True` iff the row exists, `revoked_at IS NULL`, and `expires_at > now()`.

#### `SqlalchemyAdminUserRepository` — `adapters/driven/sqlalchemy_admin_user_repository.py`

```python
"""SQLAlchemy 2 (async) implementation of AdminUserRepository."""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.kernel.shared_kernel.types import Email, Timestamp, UserId
from naruszenia.slices.auth.domain.entities import AdminUser


@dataclass(frozen=True)
class SqlalchemyAdminUserRepository:
    """Reads and updates admin user records via an async SQLAlchemy session.

    Composed with the session — not a subclass of any base repository.
    """

    session: AsyncSession

    async def find_by_email(self, email: Email) -> AdminUser | None:
        """Return the admin matching ``email``, or None."""
        ...  # SELECT from admin_user WHERE email = :email

    async def update_last_login(self, user_id: UserId, at: Timestamp) -> None:
        """Update last_login_at for ``user_id``."""
        ...  # UPDATE admin_user SET last_login_at = :at WHERE id = :user_id
```

#### `SqlalchemyRefreshTokenStore` — `adapters/driven/sqlalchemy_refresh_token_store.py`

```python
"""SQLAlchemy 2 (async) implementation of RefreshTokenStore."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.kernel.shared_kernel.types import Timestamp, UserId


@dataclass(frozen=True)
class SqlalchemyRefreshTokenStore:
    """Tracks active refresh tokens for revocability.

    Soft-deletes via ``revoked_at`` column — rows are never hard-deleted,
    preserving the forensic record of issued tokens.
    """

    session: AsyncSession

    async def add(self, token_id: str, user_id: UserId, expires_at: Timestamp) -> None:
        """Insert a new active refresh token record."""
        ...

    async def is_active(self, token_id: str) -> bool:
        """Return True iff token exists, is not revoked, and has not expired."""
        ...

    async def revoke(self, token_id: str) -> None:
        """Set revoked_at to now() for the token row (idempotent)."""
        ...
```

---

## Migration outline

File: `backend/alembic/versions/<timestamp>_add_auth_tables.py`

```
upgrade():
    op.create_table("admin_user",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("email", sa.Text(), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="TRUE"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("last_login_at", sa.TIMESTAMP(timezone=True), nullable=True),
    )
    op.create_index("idx_admin_user_email", "admin_user", ["email"], unique=True)

    op.create_table("refresh_token",
        sa.Column("id", sa.Text(), primary_key=True),  # jti UUID string
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("expires_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("revoked_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["admin_user.id"], ondelete="CASCADE"),
    )
    op.create_index("idx_refresh_token_user_id", "refresh_token", ["user_id"])

downgrade():
    op.drop_table("refresh_token")
    op.drop_table("admin_user")
```

---

## Decision log

### 1. Why JWT not server-side sessions?

Server-side sessions require a shared session store (Redis or DB row) that must be
read on every request. JWT access tokens are verified in memory — the backend
validates the signature without a database round-trip. This keeps read-heavy
admin endpoints under the NFR-001 p95 < 200 ms target even as the number of
concurrent admin sessions grows. The stateless nature also simplifies horizontal
scaling if the application is ever replicated.

The one downside — an issued access token cannot be immediately revoked — is
mitigated by the 15-minute TTL and by the `RefreshTokenStore` ensuring that a
logged-out admin cannot obtain a new access token even if the old one has not
yet expired.

### 2. Why both access token + refresh token, not a single long-lived token?

A single long-lived token would need to be stored somewhere accessible to
JavaScript or sent in every request header. If stored in `localStorage` it is
vulnerable to XSS; if stored in an httpOnly cookie it cannot be read by
JavaScript for use as a Bearer token in `Authorization` headers.

The dual-token pattern separates concerns: the access token (short-lived, in
memory) is used as a Bearer token; the refresh token (long-lived, httpOnly
cookie) is exchanged silently for a new access token. An XSS attacker cannot
steal the refresh token (httpOnly), and the access token expires within 15
minutes. This is the pattern described in
`docs/research/architektura-szkic.md §2` and mapped to `A07` in §4.

### 3. Why write a LOGIN_FAILURE audit event, not just LOGIN_SUCCESS?

The Art. 33 (5) RODO internal register requirement (`docs/research/regulacje.md §4`)
and the OWASP A09 mapping (`docs/research/architektura-szkic.md §4`) both require
comprehensive security logging. Failed login attempts are the primary forensic
signal for credential-stuffing and brute-force attacks. Without `LOGIN_FAILURE`
events, an attacker who tried 10,000 passwords before succeeding would leave no
evidence in the audit log. With them, the admin can detect and investigate
suspicious patterns even for accounts that were never compromised.

### 4. Why no MFA in v1?

MFA would require a TOTP seed generation flow, a QR-code setup UI, and a
verification step on every login. This is significant scope for a diploma
project with a 2026-06-24 deadline. The threat model for the target audience
(small Polish NGO / clinic / university with one designated IOD) is that the
admin credentials are held by a single trusted individual in a trusted
environment — the marginal security improvement of TOTP over a strong password
+ rate limiting + httpOnly refresh cookie does not justify the UX complexity
for v1.

MFA via TOTP (RFC 6238) or WebAuthn is explicitly noted for v2.

### 5. Why is RefreshTokenStore a Protocol when JWT is self-contained?

A JWT refresh token is cryptographically self-verifiable — the backend can
decode and validate it without any database query. So why have a
`RefreshTokenStore` at all?

Because **logout must be immediate**. If we relied on JWT expiry alone, a user
who clicks "logout" would remain authenticated until the refresh token's 7-day
TTL expires. An attacker who captures the refresh cookie has a 7-day window
after the legitimate user logs out.

The `RefreshTokenStore` records every issued refresh token. On logout,
`revoke(token_id)` sets `revoked_at`. On every refresh call, `is_active` rejects
revoked tokens. This closes the post-logout window to a single request round-trip.

The `RefreshTokenStore` is a `Protocol` rather than a concrete class because:
- The domain and application layers must not depend on SQLAlchemy.
- In tests, a `FakeRefreshTokenStore` (dict-backed) replaces the SQL adapter
  without mocking.
- In principle a Redis adapter could replace the SQLAlchemy adapter without
  changing any use-case code.
