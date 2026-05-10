# Design: kernel-foundation

## Module designs

---

### `kernel/identity/public_id.py`

**Responsibility:** Format human-readable breach report IDs in `AHE-YYYY-NNN` form. The factory is a pure function — no I/O, no state. The sequence number comes from the caller (typically a repository that does `SELECT COUNT(*) ... WHERE EXTRACT(year ...) = year`).

**Shape:**

```python
from naruszenia.kernel.shared_kernel.types import PublicId

def next_public_id(year: int, last_seq: int) -> PublicId:
    """Return the next PublicId for the given calendar year.

    ``last_seq`` is the count of incidents already recorded in ``year``
    (zero-based: passing 0 yields ``AHE-YYYY-001``). The caller owns
    sequence isolation; this function is a pure formatter.

    Raises:
        ValueError: if ``year < 2000`` or ``last_seq < 0`` or ``last_seq >= 999``.
    """
    ...
```

**Composition:** `slice-incident-intake` use case calls `next_public_id(year, count)` where `count` is fetched inside the same transaction as the INSERT. The result is stored as `incident.public_id`.

---

### `kernel/observability/audit_event.py`

**Responsibility:** Define the value object (`AuditEntry`) that represents a single write to the audit log, the closed-set enum of event types used across slices, and the `AuditLog` Protocol port that slices depend on.

**Shape:**

```python
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any, Protocol
from uuid import UUID

from naruszenia.kernel.shared_kernel.types import IncidentId, UserId


class AuditEventType(StrEnum):
    """Closed set of events writable to the audit log.

    Slices use these string constants — never raw string literals — so that
    a rename is a single-point change and mypy catches typos.
    """

    INCIDENT_CREATED = "INCIDENT_CREATED"
    INCIDENT_UPDATED = "INCIDENT_UPDATED"
    STATUS_CHANGED = "STATUS_CHANGED"
    NOTE_ADDED = "NOTE_ADDED"
    ATTACHMENT_UPLOADED = "ATTACHMENT_UPLOADED"
    ADMIN_LOGIN = "ADMIN_LOGIN"
    ADMIN_LOGIN_FAILED = "ADMIN_LOGIN_FAILED"
    ADMIN_LOGOUT = "ADMIN_LOGOUT"
    EXPORT_CSV = "EXPORT_CSV"
    EXPORT_PDF = "EXPORT_PDF"
    IP_ANONYMISED = "IP_ANONYMISED"


@dataclass(frozen=True)
class AuditEntry:
    """Immutable value object representing one audit log record.

    Constructed by use cases before they call ``AuditLog.append``. The id is
    assigned here so the caller can reference it if needed; the adapter
    persists whatever id is on the entry.
    """

    event_type: AuditEventType
    incident_id: IncidentId | None = None
    actor_id: UserId | None = None
    actor_ip: str | None = None
    payload: dict[str, Any] | None = None
    id: UUID = field(default_factory=uuid.uuid4)
    occurred_at: datetime = field(default_factory=lambda: __import__('datetime').datetime.now(__import__('datetime').timezone.utc))


class AuditLog(Protocol):
    """Driven port: what slices call to persist an audit event.

    The implementer (``SqlalchemyAuditLog``) must write the row in the same
    ``AsyncSession`` as the surrounding business transaction — atomicity is
    the caller's responsibility (pass the session in via the adapter).
    """

    async def append(self, entry: AuditEntry) -> None:
        """Persist ``entry`` to the audit store.

        Must NOT swallow exceptions. The caller decides whether to roll back
        the enclosing transaction on failure.
        """
        ...
```

**Composition:** Each use case receives an `AuditLog` instance via its constructor (frozen dataclass field). `composition.py` passes `SqlalchemyAuditLog(session=session)`.

---

### `kernel/observability/sqlalchemy_audit_log.py`

**Responsibility:** SQLAlchemy-backed implementation of `AuditLog`. Inserts one row into `audit_event` per `append` call, using the `AsyncSession` it is constructed with.

**Shape:**

```python
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.kernel.observability.audit_event import AuditEntry


@dataclass(frozen=True)
class SqlalchemyAuditLog:
    """Persists audit entries to the ``audit_event`` table.

    Constructed per-request (one per ``AsyncSession``). Composed, not
    inherited. The session must be the same one used by the enclosing
    business transaction so audit writes are atomic with the operation they
    document.
    """

    session: AsyncSession

    async def append(self, entry: AuditEntry) -> None:
        """Insert one row into ``audit_event`` using the bound session.

        Raises ``sqlalchemy.exc.SQLAlchemyError`` on failure — never silent.
        """
        ...
```

---

### `kernel/persistence/base_metadata.py`

**Responsibility:** Expose the single `MetaData` instance that all SQLAlchemy mapped classes must register with. Alembic's `env.py` imports `metadata` from here for autogenerate.

**Shape:**

```python
from sqlalchemy import MetaData

metadata: MetaData = MetaData()
"""Single MetaData instance shared by all ORM-mapped tables.

Import this in every SQLAlchemy model file and pass it to ``Table(...)``
or ``DeclarativeBase(metadata=metadata)``. Alembic's ``env.py`` imports
``target_metadata = metadata`` from this module.
"""
```

**Composition:** Each slice's ORM model file does `from naruszenia.kernel.persistence.base_metadata import metadata`. No domain code imports this module.

---

### `kernel/security/rate_limiter.py`

**Responsibility:** Define the `RateLimiter` Protocol so slices can declare a dependency on rate-limiting without importing slowapi. Provide a `RateLimiterConfig` value object and a `make_slowapi_limiter` helper that composition.py calls.

**Shape:**

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class RateLimiterConfig:
    """Configuration for a single rate-limited endpoint group.

    Passed from ``composition.py`` into FastAPI routers — slices never
    read ``Settings`` directly.
    """

    limit: str
    """slowapi limit string, e.g. ``"10/minute"`` or ``"5/minute"``."""


class RateLimiter(Protocol):
    """Driving port: what a FastAPI router depends on to enforce rate limits.

    The concrete implementation is provided by slowapi and wired in
    ``composition.py``. In tests, a ``NoOpRateLimiter`` stub satisfies this
    Protocol without starting a real limiter.
    """

    def is_rate_limited(self, key: str, config: RateLimiterConfig) -> bool:
        """Return True if ``key`` has exceeded the configured limit.

        ``key`` is typically the client IP address string. Callers raise
        ``429`` when this returns True.
        """
        ...


def make_slowapi_limiter(default_limit: str = "100/minute") -> object:
    """Return a configured slowapi ``Limiter`` instance.

    The return type is ``object`` because slices must not import slowapi
    directly. ``composition.py`` receives the concrete ``Limiter`` and
    registers it with the FastAPI app via ``app.state.limiter``.
    """
    ...
```

---

### `kernel/security/tokens.py` (extension)

**Responsibility:** Add typed decode functions that enforce the `"type"` claim so a refresh token cannot be used where an access token is expected.

**New types and functions to add:**

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AccessClaims:
    """Validated claims extracted from a verified access token.

    ``sub`` is the ``UserId`` string; ``role`` is optional (injected by
    ``JwtIssuer.issue_access`` when ``claims={"role": ...}`` is passed).
    """

    sub: str
    role: str | None = None
    exp: int = 0
    iat: int = 0


@dataclass(frozen=True)
class RefreshClaims:
    """Validated claims extracted from a verified refresh token."""

    sub: str
    exp: int = 0
    iat: int = 0


def decode_access(token: str, config: JwtConfig) -> AccessClaims:
    """Decode ``token`` and return ``AccessClaims``.

    Raises:
        jwt.InvalidClaimError: if the ``type`` claim is not ``"access"``.
        jwt.ExpiredSignatureError: if the token is expired.
        jwt.PyJWTError: on any other verification failure.
    """
    ...


def decode_refresh(token: str, config: JwtConfig) -> RefreshClaims:
    """Decode ``token`` and return ``RefreshClaims``.

    Raises:
        jwt.InvalidClaimError: if the ``type`` claim is not ``"refresh"``.
        jwt.ExpiredSignatureError: if the token is expired.
        jwt.PyJWTError: on any other verification failure.
    """
    ...
```

---

### `kernel/security/headers.py`

**Responsibility:** Return a configured Starlette middleware that sets OWASP-recommended security headers. Reads nothing from `os.environ` — receives `Settings` from `composition.py`.

**Shape:**

```python
from __future__ import annotations

from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware

from naruszenia.kernel.identity.config import Settings


def add_security_headers(settings: Settings) -> Middleware:
    """Return a Starlette Middleware that sets OWASP security headers.

    Headers applied unconditionally:
      - ``X-Content-Type-Options: nosniff``
      - ``X-Frame-Options: DENY``
      - ``Referrer-Policy: strict-origin-when-cross-origin``

    Headers applied only in production:
      - ``Strict-Transport-Security: max-age=31536000; includeSubDomains``
      - ``Content-Security-Policy: default-src 'self'; script-src 'self'``

    ``composition.py`` passes this middleware to ``FastAPI(middleware=[...])``.
    """
    ...
```

---

## AuditLog sequence diagram

```mermaid
sequenceDiagram
    participant Router as HTTP Router (driving)
    participant UC as SubmitIncidentUseCase
    participant Repo as IncidentRepository (driven)
    participant AL as AuditLog (driven)
    participant DB as PostgreSQL

    Router->>UC: await uc(request)
    activate UC
    UC->>Repo: await repo.save(incident)
    Repo-->>DB: INSERT INTO incident
    UC->>AL: await audit_log.append(AuditEntry(...))
    AL-->>DB: INSERT INTO audit_event
    Note over Repo,DB: Same AsyncSession — atomic commit
    UC-->>Router: IncidentCreated(public_id=...)
    deactivate UC
```

The `AsyncSession` is created by the HTTP router's `Depends(session_factory)` dependency. Both `Repo` and `AL` receive the **same session instance** — atomicity is guaranteed by SQLAlchemy's unit of work. If `AL.append` raises, the entire transaction rolls back and the incident is not stored.

---

## Decision log

| # | Question | Decision |
|---|---|---|
| 1 | Why is `AuditLog` a Protocol not a `SqlalchemyAuditLog` directly? | Slices depend on the abstraction, not the adapter. Tests can pass a `FakeAuditLog` without a database. The Protocol has exactly one method — adding more would be ISP-violating. |
| 2 | Why does `next_public_id` take `last_seq` instead of querying the DB itself? | Pure function — no I/O, trivially testable. Sequence isolation is the repository's concern; this function formats, the repository counts. |
| 3 | Why share `MetaData` via a kernel module rather than per-slice? | Alembic autogenerate sees all tables only if they share one `MetaData`. Without this, migrations for cross-referencing foreign keys are incomplete or error-prone. |
| 4 | Why add `decode_access` / `decode_refresh` rather than using the existing `decode_token`? | `decode_token` is generic and does not enforce the `"type"` claim. A token with `"type": "refresh"` accepted as an access token is an auth bypass. Two typed functions make the distinction explicit and testable. |
| 5 | Why does `make_slowapi_limiter` return `object` not `Limiter`? | Slices (and the kernel Protocol) must not import `slowapi`. Returning `object` keeps the concrete type inside `composition.py` only. The `RateLimiter` Protocol is what callers depend on in tests. |
