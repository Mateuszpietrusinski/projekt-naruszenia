# Tasks: slice-auth

Ordered by hexagonal layer. Implement in the order shown — domain first,
then ports, then use cases, then adapters, then migration, then tests.
Run `/precommit` after every checkbox group to catch regressions early.

---

## Domain layer

- [x] Create `backend/src/naruszenia/slices/auth/__init__.py` (empty, module marker)
- [x] Create `backend/src/naruszenia/slices/auth/domain/__init__.py` (empty)
- [x] Implement `backend/src/naruszenia/slices/auth/domain/entities.py`
  - [x] `AdminUser` frozen dataclass with fields: `id: UserId`, `email: Email`, `password_hash: str`, `is_active: bool`, `last_login_at: Timestamp | None`
  - [x] Full docstring explaining the entity's responsibility
  - [x] All fields type-annotated; `from __future__ import annotations` at top
- [x] Implement `backend/src/naruszenia/slices/auth/domain/value_objects.py`
  - [x] `LoginResult` frozen dataclass: `access_token: str`, `refresh_token: str`, `expires_in: int`
  - [x] Docstring explaining it is use-case output, never persisted
- [x] Implement `backend/src/naruszenia/slices/auth/domain/exceptions.py`
  - [x] `InvalidCredentialsError(Exception)` — single exception for unknown email AND wrong password
  - [x] `AccountInactiveError(Exception)` — account exists but `is_active = False`
  - [x] `TokenError(Exception)` — refresh token expired, revoked, or malformed
  - [x] Docstring on each explaining the timing-attack resistance rationale for `InvalidCredentialsError`
- [x] Implement `backend/src/naruszenia/slices/auth/domain/events.py`
  - [x] `AuthAuditEventType(StrEnum)` with values `LOGIN_SUCCESS`, `LOGIN_FAILURE`, `LOGOUT`
  - [x] Docstring explaining these are auth-local event type constants, not a kernel extension

---

## Ports layer

- [x] Create `backend/src/naruszenia/slices/auth/application/__init__.py` (empty)
- [x] Create `backend/src/naruszenia/slices/auth/application/ports/__init__.py` (empty)
- [x] Implement `backend/src/naruszenia/slices/auth/application/ports/driving.py`
  - [x] `Login(Protocol)` — `__call__(self, *, email: str, password: str) -> LoginResult` — docstring listing raised exceptions
  - [x] `RefreshAccessToken(Protocol)` — `__call__(self, *, refresh_token: str) -> LoginResult`
  - [x] `Logout(Protocol)` — `__call__(self, *, refresh_token: str) -> None`
  - [x] Verify: no `abc.ABC`, no `abstractmethod` — Protocols only
- [x] Implement `backend/src/naruszenia/slices/auth/application/ports/driven.py`
  - [x] `AdminUserRepository(Protocol)` with:
    - [x] `async def find_by_email(self, email: Email) -> AdminUser | None`
    - [x] `async def update_last_login(self, user_id: UserId, at: Timestamp) -> None`
  - [x] `RefreshTokenStore(Protocol)` with:
    - [x] `async def add(self, token_id: str, user_id: UserId, expires_at: Timestamp) -> None`
    - [x] `async def is_active(self, token_id: str) -> bool`
    - [x] `async def revoke(self, token_id: str) -> None`
  - [x] Verify: `AuditLog` is imported from `naruszenia.kernel.observability.audit_event` — not re-declared
  - [x] Docstrings on all protocols and methods

---

## Use cases layer

- [x] Create `backend/src/naruszenia/slices/auth/application/use_cases/__init__.py` (empty)
- [x] Implement `backend/src/naruszenia/slices/auth/application/use_cases/login.py`
  - [x] `make_login(*, user_repo, token_store, audit_log, jwt_issuer, access_ttl_seconds) -> Login`
  - [x] Inner `login()` is `async`
  - [x] Constant-time behaviour: run `verify_password` even when user is `None` (dummy hash guard)
  - [x] Generate `jti` UUID and embed as claim in the refresh token via `jwt_issuer.issue_refresh(subject=..., claims={"jti": token_id})`
  - [x] Call `token_store.add(token_id, user.id, expires_at)` before returning
  - [x] Call `user_repo.update_last_login(user.id, now)` before returning
  - [x] Write `LOGIN_SUCCESS` audit event on success
  - [x] Write `LOGIN_FAILURE` audit event on failure (both unknown-email and wrong-password paths)
  - [x] Raise `InvalidCredentialsError` (never distinguish email-not-found vs wrong-password)
  - [x] Raise `AccountInactiveError` only after bcrypt check passes (is_active checked second)
  - [x] Factory docstring; inner function docstring
- [x] Implement `backend/src/naruszenia/slices/auth/application/use_cases/refresh.py`
  - [x] `make_refresh_access_token(*, token_store, jwt_issuer, jwt_config, access_ttl_seconds) -> RefreshAccessToken`
  - [x] Decode via `decode_refresh(token, jwt_config)` from kernel
  - [x] Extract `jti` from decoded claims; call `token_store.is_active(jti)`
  - [x] Raise `TokenError` if JWT decode fails or if `is_active` returns `False`
  - [x] Issue new access token; return `LoginResult` with unchanged `refresh_token`
- [x] Implement `backend/src/naruszenia/slices/auth/application/use_cases/logout.py`
  - [x] `make_logout(*, token_store, audit_log, jwt_config) -> Logout`
  - [x] If `refresh_token` is empty string, return immediately (idempotent)
  - [x] Attempt `decode_refresh`; on `PyJWTError` return silently (expired/malformed = already logged out)
  - [x] Call `token_store.revoke(jti)` if `jti` present
  - [x] Write `LOGOUT` audit event if subject can be extracted
  - [x] Never raise — always returns `None`

---

## SQLAlchemy driven adapters

- [x] Create `backend/src/naruszenia/slices/auth/adapters/__init__.py` (empty)
- [x] Create `backend/src/naruszenia/slices/auth/adapters/driven/__init__.py` (empty)
- [x] Implement `backend/src/naruszenia/slices/auth/adapters/driven/sqlalchemy_admin_user_repository.py`
  - [x] Define `admin_user` SQLAlchemy `Table` using `naruszenia.kernel.persistence.base_metadata.metadata`
  - [x] Columns: `id` (UUID PK, server_default `gen_random_uuid()`), `email` (Text, unique), `password_hash` (Text), `is_active` (Boolean, default True), `created_at` (TIMESTAMPTZ, server_default `now()`), `last_login_at` (TIMESTAMPTZ, nullable)
  - [x] `SqlalchemyAdminUserRepository` frozen dataclass holding `session: AsyncSession`
  - [x] `find_by_email`: `SELECT * FROM admin_user WHERE email = :email` via `session.execute(select(...))`; map row to `AdminUser` domain entity
  - [x] `update_last_login`: `UPDATE admin_user SET last_login_at = :at WHERE id = :user_id`
  - [x] No subclassing of any base repository class
  - [x] Full type annotations and docstrings
- [x] Implement `backend/src/naruszenia/slices/auth/adapters/driven/sqlalchemy_refresh_token_store.py`
  - [x] Define `refresh_token` SQLAlchemy `Table` using `base_metadata.metadata`
  - [x] Columns: `id` (Text PK — the `jti` UUID string), `user_id` (UUID, FK → `admin_user.id` CASCADE), `expires_at` (TIMESTAMPTZ), `created_at` (TIMESTAMPTZ, server_default `now()`), `revoked_at` (TIMESTAMPTZ, nullable)
  - [x] `SqlalchemyRefreshTokenStore` frozen dataclass holding `session: AsyncSession`
  - [x] `add`: INSERT row with `revoked_at = NULL`
  - [x] `is_active`: SELECT where `id = :token_id AND revoked_at IS NULL AND expires_at > now()`; return `True` if row found
  - [x] `revoke`: UPDATE SET `revoked_at = now()` WHERE `id = :token_id` (no-op if row not found — idempotent)
  - [x] No subclassing
  - [x] Full type annotations and docstrings

---

## HTTP driving adapter

- [x] Create `backend/src/naruszenia/slices/auth/adapters/driving/__init__.py` (empty)
- [x] Implement `backend/src/naruszenia/slices/auth/adapters/driving/http_auth.py`
  - [x] `APIRouter(prefix="/api/auth", tags=["auth"])`
  - [x] Pydantic `CredentialsRequest(BaseModel)`: `email: EmailStr`, `password: str`, `model_config = {"extra": "forbid"}`
  - [x] Pydantic `AccessTokenResponse(BaseModel)`: `access_token: str`, `token_type: str = "bearer"`, `expires_in: int`
  - [x] `POST /login` endpoint:
    - [x] Accepts `CredentialsRequest` body and `Response` object
    - [x] Calls `Login` use case via injected dependency
    - [x] On `InvalidCredentialsError` → HTTP 401 with Polish message
    - [x] On `AccountInactiveError` → HTTP 403 with Polish message
    - [x] On success: call `response.set_cookie(key="refresh_token", httponly=True, samesite="strict", secure=True, path="/api/auth", max_age=604800)`
    - [x] Return `AccessTokenResponse` (never include refresh_token in body)
  - [x] `POST /refresh` endpoint:
    - [x] Read `refresh_token` from `Cookie(default=None, alias="refresh_token")`
    - [x] If `None` → HTTP 401 "Brak tokenu odświeżającego."
    - [x] On `TokenError` → HTTP 401 "Token odświeżający wygasł lub został unieważniony."
    - [x] Return `AccessTokenResponse`
  - [x] `POST /logout` endpoint:
    - [x] Read `refresh_token` cookie (default `None`)
    - [x] Call `Logout` use case with `refresh_token or ""`
    - [x] Call `response.delete_cookie("refresh_token", path="/api/auth", httponly=True, samesite="strict", secure=True)`
    - [x] Return HTTP 204 (no body)
  - [x] Verify: no direct import of `composition.py`; use-case dependencies injected via `Depends`
  - [x] Rate-limit on `POST /login` is applied via a dependency injected from `composition.py` (not hardcoded in the router file)
  - [x] All endpoints have `summary` and `description` for OpenAPI docs
  - [x] Full module docstring

---

## Alembic migration

- [x] Generate migration: `cd backend && uv run alembic revision --autogenerate -m "add_auth_tables"`
- [x] Review generated file — verify:
  - [x] `admin_user` table created with all columns and correct defaults
  - [x] `refresh_token` table created with FK constraint and `ON DELETE CASCADE`
  - [x] `idx_admin_user_email` unique index created
  - [x] `idx_refresh_token_user_id` index created
  - [x] `downgrade()` drops `refresh_token` before `admin_user` (FK order)
- [x] Apply migration against the dev database: `uv run alembic upgrade head`
- [x] Verify no `alembic check` warnings remain

---

## Unit tests (layers 1 + 2)

- [x] Create `backend/tests/slices/auth/__init__.py`
- [x] Create `backend/tests/slices/auth/unit/__init__.py`
- [x] Implement `backend/tests/slices/auth/unit/test_admin_user_entity.py`
  - [x] `AdminUser` is immutable (frozen dataclass — attempt mutation raises `FrozenInstanceError`)
  - [x] All fields accessible with correct types
- [x] Implement `backend/tests/slices/auth/unit/test_login_use_case.py`
  - [x] `FakeAdminUserRepository` (dict-backed, satisfies Protocol)
  - [x] `FakeRefreshTokenStore` (dict-backed, satisfies Protocol)
  - [x] `FakeAuditLog` (list-backed, satisfies Protocol)
  - [x] Happy path: correct credentials → `LoginResult` with `access_token` and `refresh_token` populated
  - [x] Happy path: `last_login_at` updated in fake repo after login
  - [x] Happy path: `LOGIN_SUCCESS` event in fake audit log
  - [x] Happy path: refresh token added to fake store
  - [x] Wrong password: raises `InvalidCredentialsError`; `LOGIN_FAILURE` event recorded; last_login_at unchanged
  - [x] Unknown email: raises `InvalidCredentialsError` (same as wrong password); `LOGIN_FAILURE` event recorded
  - [x] Inactive account (correct password): raises `AccountInactiveError`; no `LOGIN_SUCCESS` event
  - [x] Timing-attack guard: bcrypt runs even when user is None (verify `verify_password` called — use a spy or check duration is non-trivial)
- [x] Implement `backend/tests/slices/auth/unit/test_refresh_use_case.py`
  - [x] Happy path: valid JWT + active token in store → new `access_token` returned, same `refresh_token`
  - [x] Expired JWT: raises `TokenError`
  - [x] Revoked token (`is_active` returns False): raises `TokenError`
  - [x] Malformed JWT string: raises `TokenError`
- [x] Implement `backend/tests/slices/auth/unit/test_logout_use_case.py`
  - [x] Happy path: valid token → `revoke` called on store, `LOGOUT` event recorded, returns `None`
  - [x] Empty string input: returns `None` without calling store or audit log
  - [x] Expired/malformed token: returns `None` silently (idempotent)
  - [x] Already revoked token: `revoke` still called (store's idempotency handles it), returns `None`

---

## Integration tests (layer 3)

- [x] Create `backend/tests/slices/auth/integration/__init__.py`
- [x] Implement `backend/tests/slices/auth/integration/test_sqlalchemy_admin_user_repository.py`
  - [x] Mark with `@pytest.mark.integration`
  - [x] Requires real PostgreSQL session (use the test session factory from kernel persistence)
  - [x] `find_by_email` returns `None` when user not found
  - [x] `find_by_email` returns correct `AdminUser` when found
  - [x] `update_last_login` persists the timestamp; subsequent `find_by_email` returns updated `last_login_at`
- [x] Implement `backend/tests/slices/auth/integration/test_sqlalchemy_refresh_token_store.py`
  - [x] Mark with `@pytest.mark.integration`
  - [x] `add` then `is_active` returns `True`
  - [x] `revoke` then `is_active` returns `False`
  - [x] `is_active` on unknown `token_id` returns `False`
  - [x] `is_active` on expired token (past `expires_at`) returns `False`
  - [x] `revoke` on already-revoked token is idempotent (no exception)

---

## BDD tests (layer 6)

- [x] Create `backend/tests/bdd/features/auth.feature` — translate all 13 scenarios from `specs/auth.md` verbatim into Gherkin syntax
  - [x] Preserve all `@PRD-###` and `@backend` tags on each scenario
  - [x] Use `Background:` for common given steps (admin user seeded)
- [x] Create `backend/tests/bdd/steps/auth_steps.py` — step definitions for every Given/When/Then step
  - [x] Use `pytest-bdd` `given`, `when`, `then` decorators
  - [x] Steps that need DB: use the integration test session factory
  - [x] Steps that check cookies: inspect `TestClient` response cookies
  - [x] Step for rate-limit scenario: send 5 valid requests then assert 6th returns 429
- [x] Create `backend/tests/bdd/test_auth_bdd.py` — `pytest-bdd` scenario bindings (import feature file + steps)
- [x] Verify: `uv run pytest -m bdd -k auth` passes all 13 scenarios

---

## Acceptance tests (layer 5)

- [x] Create `backend/tests/slices/auth/acceptance/__init__.py`
- [x] Implement `backend/tests/slices/auth/acceptance/test_auth_acceptance.py`
  - [x] Module docstring: `"""Acceptance tests for admin authentication. Covers: PRD-007, PRD-018, PRD-019."""`
  - [x] Mark with `@pytest.mark.acceptance`
  - [x] Full login → refresh → logout lifecycle against the real FastAPI app (via `httpx.AsyncClient`)
  - [x] Verify refresh token in cookie after login
  - [x] Verify access token in body after login and refresh
  - [x] Verify cookie cleared after logout
  - [x] Verify refresh fails after logout (revocation check)
  - [x] Verify rate limit returns 429 on 6th request

---

## Pre-commit verification

- [x] Run `uv run ruff check backend/src/naruszenia/slices/auth/` — no errors
- [x] Run `uv run ruff format backend/src/naruszenia/slices/auth/` — no changes
- [x] Run `uv run mypy --strict backend/src/naruszenia/slices/auth/` — no errors
- [x] Run `uv run lint-imports` — no import-linter violations (auth slice does not import other slices or `naruszenia.app`)
- [x] Run `uv run pytest -m architecture` — passes (inheritance allowlist, dependency rules)
- [x] Run `uv run pytest tests/slices/auth/unit/` — all unit tests pass
- [x] Run `uv run pytest -m integration -k auth` — all integration tests pass
- [x] Run `uv run pytest -m bdd -k auth` — all 13 BDD scenarios pass
- [x] Run `uv run pytest -m acceptance -k auth` — acceptance test passes
- [x] Run `uv run python scripts/check_acceptance_coverage.py` — PRD-007, PRD-018, PRD-019 covered; no orphans or dangling references
- [x] File new PRD entries for PRD-022, PRD-023, PRD-024 (see proposal.md "PRD gaps to file") and add corresponding acceptance test coverage
