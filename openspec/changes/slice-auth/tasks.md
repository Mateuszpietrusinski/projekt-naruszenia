# Tasks: slice-auth

Ordered by hexagonal layer. Implement in the order shown — domain first,
then ports, then use cases, then adapters, then migration, then tests.
Run `/precommit` after every checkbox group to catch regressions early.

---

## Domain layer

- [ ] Create `backend/src/naruszenia/slices/auth/__init__.py` (empty, module marker)
- [ ] Create `backend/src/naruszenia/slices/auth/domain/__init__.py` (empty)
- [ ] Implement `backend/src/naruszenia/slices/auth/domain/entities.py`
  - [ ] `AdminUser` frozen dataclass with fields: `id: UserId`, `email: Email`, `password_hash: str`, `is_active: bool`, `last_login_at: Timestamp | None`
  - [ ] Full docstring explaining the entity's responsibility
  - [ ] All fields type-annotated; `from __future__ import annotations` at top
- [ ] Implement `backend/src/naruszenia/slices/auth/domain/value_objects.py`
  - [ ] `LoginResult` frozen dataclass: `access_token: str`, `refresh_token: str`, `expires_in: int`
  - [ ] Docstring explaining it is use-case output, never persisted
- [ ] Implement `backend/src/naruszenia/slices/auth/domain/exceptions.py`
  - [ ] `InvalidCredentialsError(Exception)` — single exception for unknown email AND wrong password
  - [ ] `AccountInactiveError(Exception)` — account exists but `is_active = False`
  - [ ] `TokenError(Exception)` — refresh token expired, revoked, or malformed
  - [ ] Docstring on each explaining the timing-attack resistance rationale for `InvalidCredentialsError`
- [ ] Implement `backend/src/naruszenia/slices/auth/domain/events.py`
  - [ ] `AuthAuditEventType(StrEnum)` with values `LOGIN_SUCCESS`, `LOGIN_FAILURE`, `LOGOUT`
  - [ ] Docstring explaining these are auth-local event type constants, not a kernel extension

---

## Ports layer

- [ ] Create `backend/src/naruszenia/slices/auth/application/__init__.py` (empty)
- [ ] Create `backend/src/naruszenia/slices/auth/application/ports/__init__.py` (empty)
- [ ] Implement `backend/src/naruszenia/slices/auth/application/ports/driving.py`
  - [ ] `Login(Protocol)` — `__call__(self, *, email: str, password: str) -> LoginResult` — docstring listing raised exceptions
  - [ ] `RefreshAccessToken(Protocol)` — `__call__(self, *, refresh_token: str) -> LoginResult`
  - [ ] `Logout(Protocol)` — `__call__(self, *, refresh_token: str) -> None`
  - [ ] Verify: no `abc.ABC`, no `abstractmethod` — Protocols only
- [ ] Implement `backend/src/naruszenia/slices/auth/application/ports/driven.py`
  - [ ] `AdminUserRepository(Protocol)` with:
    - [ ] `async def find_by_email(self, email: Email) -> AdminUser | None`
    - [ ] `async def update_last_login(self, user_id: UserId, at: Timestamp) -> None`
  - [ ] `RefreshTokenStore(Protocol)` with:
    - [ ] `async def add(self, token_id: str, user_id: UserId, expires_at: Timestamp) -> None`
    - [ ] `async def is_active(self, token_id: str) -> bool`
    - [ ] `async def revoke(self, token_id: str) -> None`
  - [ ] Verify: `AuditLog` is imported from `naruszenia.kernel.observability.audit_event` — not re-declared
  - [ ] Docstrings on all protocols and methods

---

## Use cases layer

- [ ] Create `backend/src/naruszenia/slices/auth/application/use_cases/__init__.py` (empty)
- [ ] Implement `backend/src/naruszenia/slices/auth/application/use_cases/login.py`
  - [ ] `make_login(*, user_repo, token_store, audit_log, jwt_issuer, access_ttl_seconds) -> Login`
  - [ ] Inner `login()` is `async`
  - [ ] Constant-time behaviour: run `verify_password` even when user is `None` (dummy hash guard)
  - [ ] Generate `jti` UUID and embed as claim in the refresh token via `jwt_issuer.issue_refresh(subject=..., claims={"jti": token_id})`
  - [ ] Call `token_store.add(token_id, user.id, expires_at)` before returning
  - [ ] Call `user_repo.update_last_login(user.id, now)` before returning
  - [ ] Write `LOGIN_SUCCESS` audit event on success
  - [ ] Write `LOGIN_FAILURE` audit event on failure (both unknown-email and wrong-password paths)
  - [ ] Raise `InvalidCredentialsError` (never distinguish email-not-found vs wrong-password)
  - [ ] Raise `AccountInactiveError` only after bcrypt check passes (is_active checked second)
  - [ ] Factory docstring; inner function docstring
- [ ] Implement `backend/src/naruszenia/slices/auth/application/use_cases/refresh.py`
  - [ ] `make_refresh_access_token(*, token_store, jwt_issuer, jwt_config, access_ttl_seconds) -> RefreshAccessToken`
  - [ ] Decode via `decode_refresh(token, jwt_config)` from kernel
  - [ ] Extract `jti` from decoded claims; call `token_store.is_active(jti)`
  - [ ] Raise `TokenError` if JWT decode fails or if `is_active` returns `False`
  - [ ] Issue new access token; return `LoginResult` with unchanged `refresh_token`
- [ ] Implement `backend/src/naruszenia/slices/auth/application/use_cases/logout.py`
  - [ ] `make_logout(*, token_store, audit_log, jwt_config) -> Logout`
  - [ ] If `refresh_token` is empty string, return immediately (idempotent)
  - [ ] Attempt `decode_refresh`; on `PyJWTError` return silently (expired/malformed = already logged out)
  - [ ] Call `token_store.revoke(jti)` if `jti` present
  - [ ] Write `LOGOUT` audit event if subject can be extracted
  - [ ] Never raise — always returns `None`

---

## SQLAlchemy driven adapters

- [ ] Create `backend/src/naruszenia/slices/auth/adapters/__init__.py` (empty)
- [ ] Create `backend/src/naruszenia/slices/auth/adapters/driven/__init__.py` (empty)
- [ ] Implement `backend/src/naruszenia/slices/auth/adapters/driven/sqlalchemy_admin_user_repository.py`
  - [ ] Define `admin_user` SQLAlchemy `Table` using `naruszenia.kernel.persistence.base_metadata.metadata`
  - [ ] Columns: `id` (UUID PK, server_default `gen_random_uuid()`), `email` (Text, unique), `password_hash` (Text), `is_active` (Boolean, default True), `created_at` (TIMESTAMPTZ, server_default `now()`), `last_login_at` (TIMESTAMPTZ, nullable)
  - [ ] `SqlalchemyAdminUserRepository` frozen dataclass holding `session: AsyncSession`
  - [ ] `find_by_email`: `SELECT * FROM admin_user WHERE email = :email` via `session.execute(select(...))`; map row to `AdminUser` domain entity
  - [ ] `update_last_login`: `UPDATE admin_user SET last_login_at = :at WHERE id = :user_id`
  - [ ] No subclassing of any base repository class
  - [ ] Full type annotations and docstrings
- [ ] Implement `backend/src/naruszenia/slices/auth/adapters/driven/sqlalchemy_refresh_token_store.py`
  - [ ] Define `refresh_token` SQLAlchemy `Table` using `base_metadata.metadata`
  - [ ] Columns: `id` (Text PK — the `jti` UUID string), `user_id` (UUID, FK → `admin_user.id` CASCADE), `expires_at` (TIMESTAMPTZ), `created_at` (TIMESTAMPTZ, server_default `now()`), `revoked_at` (TIMESTAMPTZ, nullable)
  - [ ] `SqlalchemyRefreshTokenStore` frozen dataclass holding `session: AsyncSession`
  - [ ] `add`: INSERT row with `revoked_at = NULL`
  - [ ] `is_active`: SELECT where `id = :token_id AND revoked_at IS NULL AND expires_at > now()`; return `True` if row found
  - [ ] `revoke`: UPDATE SET `revoked_at = now()` WHERE `id = :token_id` (no-op if row not found — idempotent)
  - [ ] No subclassing
  - [ ] Full type annotations and docstrings

---

## HTTP driving adapter

- [ ] Create `backend/src/naruszenia/slices/auth/adapters/driving/__init__.py` (empty)
- [ ] Implement `backend/src/naruszenia/slices/auth/adapters/driving/http_auth.py`
  - [ ] `APIRouter(prefix="/api/auth", tags=["auth"])`
  - [ ] Pydantic `CredentialsRequest(BaseModel)`: `email: EmailStr`, `password: str`, `model_config = {"extra": "forbid"}`
  - [ ] Pydantic `AccessTokenResponse(BaseModel)`: `access_token: str`, `token_type: str = "bearer"`, `expires_in: int`
  - [ ] `POST /login` endpoint:
    - [ ] Accepts `CredentialsRequest` body and `Response` object
    - [ ] Calls `Login` use case via injected dependency
    - [ ] On `InvalidCredentialsError` → HTTP 401 with Polish message
    - [ ] On `AccountInactiveError` → HTTP 403 with Polish message
    - [ ] On success: call `response.set_cookie(key="refresh_token", httponly=True, samesite="strict", secure=True, path="/api/auth", max_age=604800)`
    - [ ] Return `AccessTokenResponse` (never include refresh_token in body)
  - [ ] `POST /refresh` endpoint:
    - [ ] Read `refresh_token` from `Cookie(default=None, alias="refresh_token")`
    - [ ] If `None` → HTTP 401 "Brak tokenu odświeżającego."
    - [ ] On `TokenError` → HTTP 401 "Token odświeżający wygasł lub został unieważniony."
    - [ ] Return `AccessTokenResponse`
  - [ ] `POST /logout` endpoint:
    - [ ] Read `refresh_token` cookie (default `None`)
    - [ ] Call `Logout` use case with `refresh_token or ""`
    - [ ] Call `response.delete_cookie("refresh_token", path="/api/auth", httponly=True, samesite="strict", secure=True)`
    - [ ] Return HTTP 204 (no body)
  - [ ] Verify: no direct import of `composition.py`; use-case dependencies injected via `Depends`
  - [ ] Rate-limit on `POST /login` is applied via a dependency injected from `composition.py` (not hardcoded in the router file)
  - [ ] All endpoints have `summary` and `description` for OpenAPI docs
  - [ ] Full module docstring

---

## Alembic migration

- [ ] Generate migration: `cd backend && uv run alembic revision --autogenerate -m "add_auth_tables"`
- [ ] Review generated file — verify:
  - [ ] `admin_user` table created with all columns and correct defaults
  - [ ] `refresh_token` table created with FK constraint and `ON DELETE CASCADE`
  - [ ] `idx_admin_user_email` unique index created
  - [ ] `idx_refresh_token_user_id` index created
  - [ ] `downgrade()` drops `refresh_token` before `admin_user` (FK order)
- [ ] Apply migration against the dev database: `uv run alembic upgrade head`
- [ ] Verify no `alembic check` warnings remain

---

## Unit tests (layers 1 + 2)

- [ ] Create `backend/tests/slices/auth/__init__.py`
- [ ] Create `backend/tests/slices/auth/unit/__init__.py`
- [ ] Implement `backend/tests/slices/auth/unit/test_admin_user_entity.py`
  - [ ] `AdminUser` is immutable (frozen dataclass — attempt mutation raises `FrozenInstanceError`)
  - [ ] All fields accessible with correct types
- [ ] Implement `backend/tests/slices/auth/unit/test_login_use_case.py`
  - [ ] `FakeAdminUserRepository` (dict-backed, satisfies Protocol)
  - [ ] `FakeRefreshTokenStore` (dict-backed, satisfies Protocol)
  - [ ] `FakeAuditLog` (list-backed, satisfies Protocol)
  - [ ] Happy path: correct credentials → `LoginResult` with `access_token` and `refresh_token` populated
  - [ ] Happy path: `last_login_at` updated in fake repo after login
  - [ ] Happy path: `LOGIN_SUCCESS` event in fake audit log
  - [ ] Happy path: refresh token added to fake store
  - [ ] Wrong password: raises `InvalidCredentialsError`; `LOGIN_FAILURE` event recorded; last_login_at unchanged
  - [ ] Unknown email: raises `InvalidCredentialsError` (same as wrong password); `LOGIN_FAILURE` event recorded
  - [ ] Inactive account (correct password): raises `AccountInactiveError`; no `LOGIN_SUCCESS` event
  - [ ] Timing-attack guard: bcrypt runs even when user is None (verify `verify_password` called — use a spy or check duration is non-trivial)
- [ ] Implement `backend/tests/slices/auth/unit/test_refresh_use_case.py`
  - [ ] Happy path: valid JWT + active token in store → new `access_token` returned, same `refresh_token`
  - [ ] Expired JWT: raises `TokenError`
  - [ ] Revoked token (`is_active` returns False): raises `TokenError`
  - [ ] Malformed JWT string: raises `TokenError`
- [ ] Implement `backend/tests/slices/auth/unit/test_logout_use_case.py`
  - [ ] Happy path: valid token → `revoke` called on store, `LOGOUT` event recorded, returns `None`
  - [ ] Empty string input: returns `None` without calling store or audit log
  - [ ] Expired/malformed token: returns `None` silently (idempotent)
  - [ ] Already revoked token: `revoke` still called (store's idempotency handles it), returns `None`

---

## Integration tests (layer 3)

- [ ] Create `backend/tests/slices/auth/integration/__init__.py`
- [ ] Implement `backend/tests/slices/auth/integration/test_sqlalchemy_admin_user_repository.py`
  - [ ] Mark with `@pytest.mark.integration`
  - [ ] Requires real PostgreSQL session (use the test session factory from kernel persistence)
  - [ ] `find_by_email` returns `None` when user not found
  - [ ] `find_by_email` returns correct `AdminUser` when found
  - [ ] `update_last_login` persists the timestamp; subsequent `find_by_email` returns updated `last_login_at`
- [ ] Implement `backend/tests/slices/auth/integration/test_sqlalchemy_refresh_token_store.py`
  - [ ] Mark with `@pytest.mark.integration`
  - [ ] `add` then `is_active` returns `True`
  - [ ] `revoke` then `is_active` returns `False`
  - [ ] `is_active` on unknown `token_id` returns `False`
  - [ ] `is_active` on expired token (past `expires_at`) returns `False`
  - [ ] `revoke` on already-revoked token is idempotent (no exception)

---

## BDD tests (layer 6)

- [ ] Create `backend/tests/bdd/features/auth.feature` — translate all 13 scenarios from `specs/auth.md` verbatim into Gherkin syntax
  - [ ] Preserve all `@PRD-###` and `@backend` tags on each scenario
  - [ ] Use `Background:` for common given steps (admin user seeded)
- [ ] Create `backend/tests/bdd/steps/auth_steps.py` — step definitions for every Given/When/Then step
  - [ ] Use `pytest-bdd` `given`, `when`, `then` decorators
  - [ ] Steps that need DB: use the integration test session factory
  - [ ] Steps that check cookies: inspect `TestClient` response cookies
  - [ ] Step for rate-limit scenario: send 5 valid requests then assert 6th returns 429
- [ ] Create `backend/tests/bdd/test_auth_bdd.py` — `pytest-bdd` scenario bindings (import feature file + steps)
- [ ] Verify: `uv run pytest -m bdd -k auth` passes all 13 scenarios

---

## Acceptance tests (layer 5)

- [ ] Create `backend/tests/slices/auth/acceptance/__init__.py`
- [ ] Implement `backend/tests/slices/auth/acceptance/test_auth_acceptance.py`
  - [ ] Module docstring: `"""Acceptance tests for admin authentication. Covers: PRD-007, PRD-018, PRD-019."""`
  - [ ] Mark with `@pytest.mark.acceptance`
  - [ ] Full login → refresh → logout lifecycle against the real FastAPI app (via `httpx.AsyncClient`)
  - [ ] Verify refresh token in cookie after login
  - [ ] Verify access token in body after login and refresh
  - [ ] Verify cookie cleared after logout
  - [ ] Verify refresh fails after logout (revocation check)
  - [ ] Verify rate limit returns 429 on 6th request

---

## Pre-commit verification

- [ ] Run `uv run ruff check backend/src/naruszenia/slices/auth/` — no errors
- [ ] Run `uv run ruff format backend/src/naruszenia/slices/auth/` — no changes
- [ ] Run `uv run mypy --strict backend/src/naruszenia/slices/auth/` — no errors
- [ ] Run `uv run lint-imports` — no import-linter violations (auth slice does not import other slices or `naruszenia.app`)
- [ ] Run `uv run pytest -m architecture` — passes (inheritance allowlist, dependency rules)
- [ ] Run `uv run pytest tests/slices/auth/unit/` — all unit tests pass
- [ ] Run `uv run pytest -m integration -k auth` — all integration tests pass
- [ ] Run `uv run pytest -m bdd -k auth` — all 13 BDD scenarios pass
- [ ] Run `uv run pytest -m acceptance -k auth` — acceptance test passes
- [ ] Run `uv run python scripts/check_acceptance_coverage.py` — PRD-007, PRD-018, PRD-019 covered; no orphans or dangling references
- [ ] File new PRD entries for PRD-022, PRD-023, PRD-024 (see proposal.md "PRD gaps to file") and add corresponding acceptance test coverage
