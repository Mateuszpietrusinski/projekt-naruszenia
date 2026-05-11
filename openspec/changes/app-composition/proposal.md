# Proposal: app-composition

## Why

Six capabilities (kernel + 5 slices: incident-intake, auth, admin-review, audit-log, attachments) are implemented, tested, and archived. None of them is wired together yet: `backend/src/naruszenia/app/composition.py` still has the placeholder body that only builds an `AppContext` from kernel primitives. `app/main.py` exposes only `/health`. Without this change there is no runnable application — `uvicorn naruszenia.app.main:app` starts a FastAPI process but no slice endpoints are mounted.

The composition root is **the ONLY** module that may import across slices and kernel (enforced by import-linter). All adapter wiring, session-per-request handling, scheduler registration, and router mounting MUST happen here.

`docs/research/architektura-szkic.md §2` mandates a single deployable assembled at composition time; this change delivers it.

## What

- Extend `AppContext` to expose: `engine`, `session_factory`, `event_bus`, `jwt_issuer`, `rate_limiter` (slowapi Limiter), `file_storage` (LocalFileStorage), `mime_validator` (MagicMimeValidator).
- A `get_session` FastAPI dependency factory that yields an `AsyncSession` per request.
- A `require_admin` FastAPI dependency factory that decodes the JWT (via kernel `decode_access`) and returns the admin `UserId`.
- For each slice, a `_wire_<slice>(app, ctx, session_dep, require_admin_dep)` helper that:
  - Constructs the slice's driven adapters (SQLAlchemy repos, event publishers, clocks, etc.).
  - Builds use cases via the slice's `make_*` factories.
  - Constructs the slice's HTTP router and mounts it.
- `main.py` updates `_register_routers` to call each `_wire_<slice>` in turn.
- A FastAPI `lifespan` context manager that:
  - On startup: optionally runs `alembic upgrade head` (gated on a flag) — out of scope for this change; document for follow-up.
  - On shutdown: disposes the SQLAlchemy engine.
- Optional `production`-only APScheduler that registers the audit-log slice's `anonymise_old_ips` (daily) and `enforce_retention` (daily) jobs. Development env skips scheduler.
- An admin-seed CLI command (`naruszenia seed-admin <email> <password>`) so the auth slice has at least one bootstrap user.
- A minimal end-to-end BDD scenario that:
  - Builds the composed app via FastAPI `TestClient`.
  - Submits an anonymous incident via `POST /api/incidents`.
  - Asserts the returned `public_id` matches the AHE format.
  - Asserts the audit_event table has one `INCIDENT_CREATED` row.

## Affected files

**Modified:**
- `backend/src/naruszenia/app/composition.py`
- `backend/src/naruszenia/app/main.py`
- `backend/src/naruszenia/app/cli.py` (add `seed-admin` command)

**New:**
- `backend/src/naruszenia/app/dependencies.py` — `get_session`, `require_admin` factories.
- `backend/src/naruszenia/app/wiring/__init__.py`
- `backend/src/naruszenia/app/wiring/<slice>.py` — six tiny `_wire_<slice>` helpers (or one `wiring.py` if compact enough).
- `backend/tests/acceptance/test_app_composition_acceptance.py` — covers PRD-021 (TLS headers wired) + smoke for the assembled app.
- `backend/tests/bdd/features/app-composition.feature` + `test_app_composition_bdd.py` — 1 end-to-end smoke scenario.

## Risks

1. **Circular imports.** Composition imports across slices; if any slice or kernel module imports `naruszenia.app`, the import graph breaks. Mitigate: the existing import-linter contracts already forbid this; this change just respects them.
2. **Session lifecycle leak.** A misconfigured `get_session` dependency may leak transactions. Mitigate: use `async with session_factory() as session: yield session` — the canonical pattern.
3. **Scheduler-in-test interference.** APScheduler started during `TestClient` test runs would cause flaky tests. Mitigate: scheduler attaches only when `settings.is_production`; tests run with `development` and skip it.
4. **Admin seed in code.** Hardcoding credentials would be a CVE. Mitigate: `seed-admin` reads email + password from CLI args (never `.env`), bcrypt-hashes the password, writes one row. Document in README the seed-then-rotate flow.
