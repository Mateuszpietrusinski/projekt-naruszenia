# Tasks: app-composition

Implementer: manual (composition root is the ONE place that imports across all slices).
Scope: `backend/src/naruszenia/app/**` and `backend/tests/{acceptance,bdd}/*app_composition*`.
Do NOT touch any slice or kernel internals.

---

## 1. AppContext expansion

- [x] 1.1 Extend `AppContext` dataclass with `rate_limiter`, `jwt_config`, `file_storage`, `mime_validator` fields.
- [x] 1.2 Update `build_context(settings)` to construct all extended fields.
- [x] 1.3 Add module docstring noting "ONLY module allowed to import across all slices + kernel".

## 2. Dependencies module

- [x] 2.1 Create `backend/src/naruszenia/app/dependencies.py`.
- [x] 2.2 Implement `get_session(factory)` async generator dependency (auto-commit on success, rollback on exception).
- [x] 2.3 Implement `make_require_admin(jwt_config)` factory returning the FastAPI dep callable.

## 3. Wiring helpers (one per slice)

- [x] 3.1 Create `backend/src/naruszenia/app/wiring/__init__.py`.
- [x] 3.2 `wiring/intake.py` — `_wire_intake(app, ctx, session_dep, _require_admin_dep)`.
- [x] 3.3 `wiring/auth.py` — `_wire_auth(app, ctx, session_dep)`.
- [x] 3.4 `wiring/admin_review.py` — `_wire_admin_review(app, ctx, session_dep, require_admin_dep)`.
- [x] 3.5 `wiring/audit_log.py` — `_wire_audit_log(app, ctx, session_dep, require_admin_dep)`.
- [x] 3.6 `wiring/attachments.py` — `_wire_attachments(app, ctx, session_dep, require_admin_dep)`.

## 4. main.py update

- [x] 4.1 Update `_lifespan` to build `AppContext`, attach to `app.state.ctx`, register slowapi limiter, call each `_wire_<slice>`, register security-headers middleware, register CORS.
- [x] 4.2 Engine disposed on shutdown.

## 5. CLI seed-admin

- [x] 5.1 Add `seed_admin` Typer subcommand to `app/cli.py`.
- [x] 5.2 Run example: `uv run naruszenia seed-admin alice@example.com 'Sup3rS3cret!'`.

## 6. Acceptance + BDD

- [x] 6.1 `tests/acceptance/test_app_composition_acceptance.py` — `Covers: PRD-021`.
- [x] 6.2 `tests/bdd/features/app-composition.feature` — 3 scenarios.
- [x] 6.3 `tests/bdd/test_app_composition_bdd.py` — step defs + scenarios binding.

## 7. Verification

- [x] 7.1 `uv run ruff check && uv run ruff format --check`
- [x] 7.2 `uv run mypy --strict src/`
- [x] 7.3 `uv run pytest -m architecture`
- [x] 7.4 `uv run lint-imports`
- [x] 7.5 `uv run pytest -q` — all green
- [x] 7.6 Smoke: `uv run uvicorn naruszenia.app.main:app --port 8000` boots without error.
