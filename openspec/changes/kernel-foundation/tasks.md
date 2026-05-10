# Tasks: kernel-foundation

Implementer: `kernel-builder` agent.
Scope: `backend/src/naruszenia/kernel/**` and `backend/tests/kernel/**`.
Do NOT touch `backend/src/naruszenia/app/composition.py` or any slice.

Each task is scoped to ≤ 30 minutes. Check off as you complete.

---

## 1. `kernel/identity/public_id.py`

- [ ] 1.1 Create `backend/src/naruszenia/kernel/identity/public_id.py` with `next_public_id(year: int, last_seq: int) -> PublicId`. Formatting rule: `f"AHE-{year}-{last_seq + 1:03d}"`. Import `PublicId` from `kernel.shared_kernel.types`. Add full docstring and type hints.
- [ ] 1.2 Add `ValueError` guards: `year < 2000`, `last_seq < 0`, `last_seq >= 999`.
- [ ] 1.3 Create `backend/tests/kernel/__init__.py` (empty, if not present).
- [ ] 1.4 Create `backend/tests/kernel/test_public_id.py` with unit tests covering:
  - `last_seq=0` → `"AHE-{year}-001"`
  - `last_seq=41` → `"AHE-{year}-042"`
  - year boundary: different year → correct prefix
  - `last_seq=-1` raises `ValueError`
  - `last_seq=999` raises `ValueError`
  - `year=1999` raises `ValueError`

---

## 2. `kernel/observability/` — AuditEntry value object + AuditLog Protocol

- [ ] 2.1 Create `backend/src/naruszenia/kernel/observability/__init__.py` (empty).
- [ ] 2.2 Create `backend/src/naruszenia/kernel/observability/audit_event.py`:
  - `AuditEventType(StrEnum)` with all 11 values listed in `design.md`.
  - `AuditEntry` frozen dataclass with fields: `event_type`, `incident_id`, `actor_id`, `actor_ip`, `payload`, `id` (default `uuid4()`), `occurred_at` (default UTC now). Use `field(default_factory=...)` for mutable defaults. Full docstrings on class and every field.
  - `AuditLog(Protocol)` with one method: `async def append(self, entry: AuditEntry) -> None`. Docstring must state atomicity contract.
- [ ] 2.3 Verify `AuditLog` satisfies mypy `--strict` (no `Any` leaks in the Protocol).
- [ ] 2.4 Create `backend/tests/kernel/test_audit_log.py` with unit tests for `AuditEntry`:
  - Default `id` is a valid UUID.
  - Default `occurred_at` is timezone-aware.
  - Two `AuditEntry` instances with same field values but different default `id` are not equal (frozen dataclass identity by field).
  - `AuditEventType` values match the string literals (spot-check 3 values).

---

## 3. `kernel/observability/sqlalchemy_audit_log.py` — concrete AuditLog adapter

- [ ] 3.1 Create `backend/src/naruszenia/kernel/observability/sqlalchemy_audit_log.py`:
  - `SqlalchemyAuditLog` as a `@dataclass(frozen=True)` with field `session: AsyncSession`.
  - `async def append(self, entry: AuditEntry) -> None` — constructs an ORM row object from `entry` and calls `self.session.add(row)`. No `commit` here — commit is the caller's responsibility.
  - Import the ORM model from `kernel.observability.models` (task 3.2 below) — do not define models in this file.
  - Docstring must say "does not commit; caller owns the transaction".
- [ ] 3.2 Create `backend/src/naruszenia/kernel/observability/models.py`:
  - `AuditEventRow` — SQLAlchemy `Table` or mapped class using `metadata` from `kernel.persistence.base_metadata`. Columns: `id UUID PK`, `incident_id UUID nullable FK`, `actor_id UUID nullable FK`, `actor_ip TEXT nullable`, `event_type TEXT NOT NULL`, `payload JSONB nullable`, `created_at TIMESTAMPTZ NOT NULL DEFAULT now()`. Use `kernel.persistence.base_metadata.metadata`.
  - No domain logic in this file — only ORM mapping.
- [ ] 3.3 Create `backend/tests/kernel/test_audit_log_adapter.py` with integration tests (`@pytest.mark.integration`):
  - `SqlalchemyAuditLog.append` adds one row to the session `new` objects.
  - A subsequent flush reveals the row with correct `event_type`.
  - A broken session (mock raising `SQLAlchemyError`) causes `append` to propagate the error.

---

## 4. `kernel/persistence/base_metadata.py`

- [ ] 4.1 Create `backend/src/naruszenia/kernel/persistence/base_metadata.py` with a single module-level `metadata = MetaData()`. Add a module docstring explaining the shared-metadata pattern and that Alembic's `env.py` must import `target_metadata = metadata` from this module.
- [ ] 4.2 Verify that `kernel.observability.models` imports `metadata` from here (not a new `MetaData()`).
- [ ] 4.3 Add a note in the module docstring: "Do NOT import from slices or from `naruszenia.app` — import-linter enforces this."

---

## 5. `kernel/security/rate_limiter.py`

- [ ] 5.1 Create `backend/src/naruszenia/kernel/security/rate_limiter.py`:
  - `RateLimiterConfig` frozen dataclass with field `limit: str`. Docstring: "slowapi limit string e.g. `10/minute`".
  - `RateLimiter(Protocol)` with `def is_rate_limited(self, key: str, config: RateLimiterConfig) -> bool`. Docstring must note this is a synchronous check; the actual limit increment happens in the slowapi middleware.
  - `make_slowapi_limiter(default_limit: str = "100/minute") -> object` — imports `slowapi.Limiter` lazily inside the function body (so the Protocol file does not import slowapi at module level), constructs and returns the limiter. Return type is `object`.
- [ ] 5.2 Create `backend/tests/kernel/test_rate_limiter.py` with unit tests:
  - `RateLimiterConfig(limit="10/minute")` stores the limit string.
  - A `FakeRateLimiter` that implements the `RateLimiter` Protocol structurally (no explicit inheritance) is accepted by mypy (Protocol structural check).

---

## 6. `kernel/security/tokens.py` — extend with typed decode functions

- [ ] 6.1 Add `AccessClaims` and `RefreshClaims` frozen dataclasses (fields per `design.md`) to the existing `tokens.py`. Place them **before** the `JwtIssuer` class.
- [ ] 6.2 Add `decode_access(token: str, config: JwtConfig) -> AccessClaims`:
  - Call `decode_token(token, config)`.
  - Check `raw["type"] == "access"`; if not, raise `jwt.InvalidClaimError("Expected type=access")`.
  - Construct and return `AccessClaims(sub=raw["sub"], role=raw.get("role"), exp=raw["exp"], iat=raw["iat"])`.
  - Full docstring with Raises section.
- [ ] 6.3 Add `decode_refresh(token: str, config: JwtConfig) -> RefreshClaims`:
  - Same pattern; check `raw["type"] == "refresh"`.
  - Raises section in docstring.
- [ ] 6.4 Extend `backend/tests/kernel/test_tokens.py` (create if absent) with unit tests:
  - `issue_access` → `decode_access`: roundtrip preserves `sub` and `role`.
  - `decode_access` on a refresh token raises `jwt.PyJWTError` (or subclass).
  - `decode_refresh` on an access token raises `jwt.PyJWTError` (or subclass).
  - Expired access token (TTL=-1 minutes) raises `jwt.ExpiredSignatureError`.
  - Expired refresh token (TTL=-1 days) raises `jwt.ExpiredSignatureError`.

---

## 7. `kernel/security/headers.py`

- [ ] 7.1 Create `backend/src/naruszenia/kernel/security/headers.py`:
  - `add_security_headers(settings: Settings) -> Middleware`.
  - Define an inner `_SecurityHeadersMiddleware(BaseHTTPMiddleware)` class (inheriting `BaseHTTPMiddleware` is allowed — it is a Starlette base). Note: `BaseHTTPMiddleware` must be on the allowlist for the architecture test or the implementation must use `Middleware(BaseHTTPMiddleware, ...)` pattern directly. Use `BaseHTTPMiddleware` subclass only if it passes the arch test; otherwise use a Starlette pure ASGI middleware (a callable class, no inheritance).
  - Headers set unconditionally: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`.
  - Headers set in production only: `Strict-Transport-Security: max-age=31536000; includeSubDomains`, `Content-Security-Policy: default-src 'self'; script-src 'self'`.
  - Return `Middleware(cls, settings=settings)` where `cls` is the middleware class.
- [ ] 7.2 Check the arch-test allowlist in `tests/architecture/test_inheritance.py`. If `BaseHTTPMiddleware` is not on the allowlist, use the pure-ASGI pattern (no subclass):
  ```python
  class _SecurityHeadersMiddleware:  # no base class
      def __init__(self, app: ASGIApp, settings: Settings) -> None: ...
      async def __call__(self, scope, receive, send): ...
  ```
  Update `test_inheritance.py` allowlist only if `BaseHTTPMiddleware` is legitimately needed (document the reason).
- [ ] 7.3 Add unit test in `backend/tests/kernel/test_headers.py`:
  - In development mode, response includes `X-Frame-Options: DENY` but NOT `Strict-Transport-Security`.
  - In production mode, response includes both `X-Frame-Options: DENY` and `Strict-Transport-Security`.

---

## 8. BDD scenarios — translate specs to executable feature file + steps

- [ ] 8.1 Create `backend/tests/bdd/features/kernel.feature` by translating all 12 scenarios from `openspec/changes/kernel-foundation/specs/kernel.md` verbatim into Gherkin. Use `@KERNEL` and `@PRD-###` tags exactly as specified.
- [ ] 8.2 Create `backend/tests/bdd/steps/kernel_steps.py` with step-definition stubs for every Given/When/Then in `kernel.feature`. Each stub must be importable and must `assert False, "not implemented"` until filled in.
- [ ] 8.3 Create `backend/tests/bdd/test_kernel_bdd.py`:
  - `pytestmark = pytest.mark.bdd`
  - `scenarios("kernel.feature")`
  - Imports from `kernel_steps`.
- [ ] 8.4 Fill in step definitions for Scenarios 1–2 (PublicId) in `kernel_steps.py`.
- [ ] 8.5 Fill in step definitions for Scenario 3 (bcrypt roundtrip).
- [ ] 8.6 Fill in step definitions for Scenarios 4–6 (JWT decode / expiry / type enforcement).
- [ ] 8.7 Fill in step definitions for Scenarios 7–8 (AuditLog adapter). Use `unittest.mock.AsyncMock` for the broken-session scenario.
- [ ] 8.8 Fill in step definitions for Scenarios 9–10 (RateLimiter). Use a `FakeRateLimiter` or an in-memory counter; do NOT spin up slowapi.
- [ ] 8.9 Fill in step definitions for Scenarios 11–12 (Settings). Use `monkeypatch.setenv` / `get_settings.cache_clear()` pattern.
- [ ] 8.10 Run `uv run pytest -m bdd backend/tests/bdd/test_kernel_bdd.py` and confirm all 12 scenarios pass.

---

## 9. Final checks

- [ ] 9.1 Run `uv run mypy --strict backend/src/naruszenia/kernel/` and fix all type errors.
- [ ] 9.2 Run `uv run ruff check backend/src/naruszenia/kernel/ && uv run ruff format --check backend/src/naruszenia/kernel/` — zero warnings.
- [ ] 9.3 Run `uv run pytest -m architecture` — no new violations.
- [ ] 9.4 Run `uv run lint-imports` — no new contract violations.
- [ ] 9.5 Run `uv run pytest backend/tests/kernel/` — all unit tests pass.
- [ ] 9.6 Run `/precommit` and verify all checks are green before marking this change as complete.
