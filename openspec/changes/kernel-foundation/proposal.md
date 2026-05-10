# Proposal: kernel-foundation

## Why

### PublicId factory (`kernel/identity/public_id.py`)

`docs/research/architektura-szkic.md §2` specifies that `POST /api/incidents` returns `{ public_id: "AHE-2026-001" }` to the reporter — the internal UUID must never surface. `docs/research/schema-formularza.md §1 Sekcja A` defines `report_id` as auto-generated and read-only. The `PublicId` NewType already exists in `kernel/shared_kernel/types.py`; what is missing is the factory function (`next_public_id`) that takes the current year and a sequence integer and formats them as `AHE-YYYY-NNN`. The `slice-incident-intake` use case will call this function; it cannot live inside the slice because `slice-admin-review` must also render the same id format.

### AuditLog port + SQLAlchemy adapter (`kernel/observability/`)

`docs/research/regulacje.md §4` (Art. 33 (5) RODO) mandates a documented record of every breach and every decision, including those **not** reported to UODO. `docs/research/architektura-szkic.md §3.2` specifies the `audit_event` table and §4 explicitly maps `A09 Security Logging` to "każda operacja w audit_event". Three slices write audit events in the same database transaction as the business operation — this shared write path belongs in the kernel, not duplicated per slice. The `AuditLog` Protocol defines what slices call; the SQLAlchemy adapter is the driven implementation wired in `composition.py`.

### RateLimiter port (`kernel/security/rate_limiter.py`)

`docs/research/architektura-szkic.md §4` maps `A07 Broken Auth` to "slowapi 5 req/min na /auth/login" and DoS/Flooding to "slowapi: 10 req/min na POST /incidents". `docs/prd.md PRD-017` and `PRD-018` are the traceable requirements. The rate-limiter concern is cross-cutting (shared by `slice-incident-intake` and `slice-auth`); a single kernel Protocol + slowapi helper avoids each slice pulling in slowapi directly and configuring it inconsistently.

### Shared SQLAlchemy `MetaData` (`kernel/persistence/base_metadata.py`)

`docs/research/architektura-szkic.md §3.2` defines four tables (`incident`, `user`, `audit_event`, `attachment`) that share foreign keys. SQLAlchemy `create_all` and Alembic autogenerate require a single `MetaData` instance to see all tables simultaneously. Without this the `alembic revision --autogenerate` command silently produces empty migrations. This file is pure infrastructure — no domain logic.

### `decode_access` / `decode_refresh` helpers (`kernel/security/tokens.py` extension)

The existing `decode_token` is generic but callers in `slice-auth` need typed, semantically validated decode functions that also enforce the `"type": "access"` and `"type": "refresh"` claim. `docs/research/architektura-szkic.md §2` specifies "access token: memory; refresh token: httpOnly SameSite=Strict" — separate decode paths prevent a refresh token from being accepted where an access token is required (a class of auth bypass vulnerabilities).

### Security headers middleware helper (`kernel/security/headers.py`)

`docs/research/architektura-szkic.md §4` maps `A05 Security Misconfiguration` to "CORS whitelist; headers X-Content-Type-Options, X-Frame-Options, HSTS, CSP". `docs/prd.md PRD-021` formalises this. A thin `add_security_headers` function returns a Starlette `Middleware` configured from `Settings` — slices never configure HTTP headers themselves.

## What

- `kernel/identity/public_id.py` — `next_public_id(year: int, last_seq: int) -> PublicId` factory function; formatting rule `AHE-{year}-{seq:03d}`.
- `kernel/observability/__init__.py` — package init.
- `kernel/observability/audit_event.py` — `AuditEventType` StrEnum, `AuditEntry` frozen dataclass (value object), `AuditLog` Protocol port.
- `kernel/observability/sqlalchemy_audit_log.py` — `SqlalchemyAuditLog` (concrete, composed, no inheritance) backed by `AsyncSession`.
- `kernel/persistence/base_metadata.py` — module-level `metadata = MetaData()` shared across all SQLAlchemy mapped classes.
- `kernel/security/rate_limiter.py` — `RateLimiterConfig` frozen dataclass; `RateLimiter` Protocol; `make_slowapi_limiter` helper that returns a configured `Limiter` instance.
- `kernel/security/tokens.py` (extend) — `decode_access(token, config) -> AccessClaims`; `decode_refresh(token, config) -> RefreshClaims`; `AccessClaims` and `RefreshClaims` frozen dataclasses.
- `kernel/security/headers.py` — `add_security_headers(settings) -> Middleware` factory.

## Affected files

**New files:**
- `backend/src/naruszenia/kernel/identity/public_id.py`
- `backend/src/naruszenia/kernel/observability/__init__.py`
- `backend/src/naruszenia/kernel/observability/audit_event.py`
- `backend/src/naruszenia/kernel/observability/sqlalchemy_audit_log.py`
- `backend/src/naruszenia/kernel/persistence/base_metadata.py`
- `backend/src/naruszenia/kernel/security/rate_limiter.py`
- `backend/src/naruszenia/kernel/security/headers.py`
- `backend/tests/bdd/features/kernel.feature`
- `backend/tests/bdd/steps/kernel_steps.py`
- `backend/tests/bdd/test_kernel_bdd.py`
- `backend/tests/kernel/test_public_id.py`
- `backend/tests/kernel/test_audit_log.py`
- `backend/tests/kernel/test_tokens.py`
- `backend/tests/kernel/test_rate_limiter.py`
- `backend/tests/kernel/__init__.py`

**Modified files:**
- `backend/src/naruszenia/kernel/security/tokens.py` — add `AccessClaims`, `RefreshClaims`, `decode_access`, `decode_refresh`.

**Not touched:**
- `backend/src/naruszenia/app/composition.py` — wiring happens in the `app-composition` change.
- Any slice file.

## Risks

1. **Over-broad `AuditLog` Protocol.** If the Protocol grows beyond what slices actually need, it becomes a de facto base class. Mitigate: define the Protocol with exactly the one method slices need (`append`); add no convenience overloads until a slice requires them.
2. **`MetaData` import cycle.** If slice ORM models import `base_metadata` and kernel observability also imports it, there is no cycle — but if `base_metadata` ever imports from slices the build breaks. Mitigate: `base_metadata.py` contains `MetaData()` and nothing else; enforce via import-linter contract.
3. **`SqlalchemyAuditLog` swallows errors silently.** Audit writes failing silently would violate the Art. 33 (5) requirement. Mitigate: the adapter raises rather than swallows; callers must ensure audit writes are inside the same transaction as the business operation.
4. **`decode_access` / `decode_refresh` claim enforcement.** If claim validation is incomplete, a refresh token may be accepted as an access token. Mitigate: both functions check the `"type"` claim explicitly and raise `jwt.InvalidClaimError` on mismatch.
5. **slowapi coupling.** If `make_slowapi_limiter` returns the concrete `Limiter` class, tests must spin up a real slowapi instance. Mitigate: slices depend on the `RateLimiter` Protocol; the concrete slowapi wiring only appears in `composition.py` (next change).
