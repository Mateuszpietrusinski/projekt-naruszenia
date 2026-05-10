# CLAUDE.md

Repository entry point for any agent (and human) working in this codebase. Terse map; the authoritative content lives in `docs/`.

## What this project is

Web application for **reporting personal data security breaches** (GDPR Art. 33/34) — student diploma project at AHE Łódź ("ZDW: Ochrona danych — Projekt", Topic 16, Group 11).

- Public form for submitting breach reports (anonymous or identified).
- Admin panel for the DPO/owner to review, classify and triage reports.
- Internal breach register (Art. 33 (5) GDPR) + export of a draft to UODO.

Primary AI contributor: **Claude Code**. Workflow tool: **OpenSpec**.
Authors: Mateusz Pietrusiński (167028) · Arleta Jędrzejczak (166998).
Deadline: 2026-06-24.

Full PRD: [docs/prd.md](docs/prd.md).

## Architecture (60 sec read)

This is a **monorepo** with two deployables that share an `openspec/` workflow and a `docs/` knowledge base.

```
projekt-naruszenia/
├── backend/    # FastAPI modular monolith (Python 3.12, uv)
├── frontend/   # React 18 + Vite + TypeScript SPA
├── docs/       # PRD, architecture, conventions, testing strategy
├── openspec/   # OpenSpec changes — proposals, design, specs, tasks
└── .claude/    # project-scoped subagents and slash commands
```

### Backend (Python)

- **Modular monolith** — single FastAPI deployable.
- **Vertical slices** — one slice per user-facing capability under `backend/src/naruszenia/slices/`. Slices may NOT import each other.
- **Hexagonal per slice** — each slice has `domain/` (pure), `application/` (use cases + ports as `typing.Protocol`), `adapters/` (driving HTTP routers + driven repositories). Dependencies point inward only.
- **Composition over inheritance, ALWAYS.**
- **Composition root** — `backend/src/naruszenia/app/composition.py` is the ONLY place that imports across all slices.
- **Env-gated** — `NARUSZENIA_ENV=development` (default) keeps the app silent and safe; `production` enables INFO logging and starts the FastAPI server with hardened defaults.

### Frontend (React + TypeScript)

- **Feature-sliced** under `frontend/src/features/` — same vertical-slice spirit but lighter (no domain/application/adapters split).
- Each feature owns its components, hooks, schemas (Zod), and API client wrapper.
- `shared/` holds cross-feature primitives (UI kit, typed fetch wrapper, design tokens).

Full diagrams and dependency rules: [docs/architecture.md](docs/architecture.md).

## Conventions (60 sec read)

- No `Base*` classes for code reuse. No `abc.ABC`. Inheritance allowlist: `Protocol`, `Enum`, `NamedTuple`, frozen dataclass, `pydantic.BaseModel`, `Exception` subclasses.
- Different "kinds" of the same concept (e.g. anonymous vs identified report) are different *configurations* of the same composed object, not subclasses.
- Each slice declares its OWN narrow Protocol ports — Interface Segregation.
- Cross-cutting concerns (audit, retry, rate-limit) are decorators or middleware, not base classes.
- Frontend: prefer React Hook Form + Zod for forms. No class components. No HOCs for code reuse.

Full rule list, traps, and idiom catalog: [docs/conventions.md](docs/conventions.md).

## Testing (60 sec read)

Five layers (backend): domain unit / application unit / adapter integration / architectural / acceptance. Every PRD requirement has a stable `PRD-###` ID; every acceptance test references its PRD ID(s); CI fails on orphans or dangling references.

Markers: `@pytest.mark.architecture`, `@pytest.mark.acceptance`, `@pytest.mark.integration`.

Frontend: component tests (Vitest + React Testing Library), e2e (Playwright — optional).

Full strategy: [docs/testing-strategy.md](docs/testing-strategy.md).

## Subagents

Project-scoped subagents under `.claude/agents/`:

| Subagent | Scope | Use for |
|----------|-------|---------|
| `kernel-builder` | `backend/src/naruszenia/kernel/**`, `backend/tests/kernel/**` | Implementing one kernel module per invocation |
| `slice-builder` | `backend/src/naruszenia/slices/<name>/**`, `backend/tests/slices/<name>/**` | Implementing a single backend slice end-to-end |
| `frontend-feature-builder` | `frontend/src/features/<name>/**`, `frontend/src/features/<name>/__tests__/**` | Building a single frontend feature end-to-end |
| `architecture-tester` | read-only | Running and reporting on `pytest -m architecture` and `lint-imports` |
| `prd-keeper` | `docs/prd.md`, backend acceptance tests | Adding/updating PRD requirements; ensuring traceability |

## Slash commands

Project-scoped commands under `.claude/commands/`:

| Command | What it does |
|---------|--------------|
| `/build-slice <name>` | Dispatches `slice-builder` scoped to backend `<name>` |
| `/build-feature <name>` | Dispatches `frontend-feature-builder` scoped to frontend `<name>` |
| `/run-arch-tests` | Runs `pytest -m architecture` + `lint-imports` |
| `/sync-prd` | Runs the PRD-traceability check |

## OpenSpec workflow

The build plan is captured as OpenSpec changes under `openspec/changes/`. To implement a change:

```
/opsx:apply <change-name>
```

Initial change roadmap (planned):
1. `scaffold-monorepo` (this initial scaffolding)
2. `kernel-foundation` — config, persistence, security, shared_kernel
3. `slice-incident-intake` — public form + POST /api/incidents
4. `slice-auth` — admin login + JWT
5. `slice-admin-review` — list, detail, status change
6. `slice-attachments` — file upload
7. `slice-audit-log` — read endpoint + middleware writes
8. `slice-export` — CSV + PDF
9. `frontend-public-form`
10. `frontend-admin-panel`
11. `app-composition` — wire everything in `composition.py`

## Common pitfalls

- **`class Foo(Bar):` for code reuse** — forbidden. Compose, don't inherit. The arch test will fail.
- **Importing across slices** — forbidden. Use the kernel or domain events.
- **Defining ports as `abc.ABC`** — forbidden. Use `typing.Protocol`.
- **A `BaseRepository`** — forbidden. Plain query helpers + per-slice sibling repo classes.
- **Importing from `naruszenia.app` in a slice or in the kernel** — forbidden.
- **Bypassing `kernel.identity.config`** — slices and kernel modules MUST NOT read `os.environ` directly.
- **Frontend: importing one feature from another** — forbidden. Use `shared/` or route-level composition.

## Dev / test / lint commands

First time after clone:

```bash
make bootstrap                          # installs uv + npm deps
make up                                 # docker compose up -d (postgres)
```

Backend:

```bash
cd backend
uv sync                                 # install
uv run pytest                           # all tests
uv run pytest -m architecture           # arch tests only (fastest signal)
uv run ruff check && uv run ruff format # lint + format
uv run mypy --strict src/               # type-check
uv run lint-imports                     # import-linter contracts
uv run alembic upgrade head             # apply migrations
uv run uvicorn naruszenia.app.main:app --reload  # dev server
```

Frontend:

```bash
cd frontend
npm install
npm run dev                             # vite dev server
npm run test                            # vitest
npm run lint                            # eslint
npm run typecheck                       # tsc --noEmit
npm run build                           # production build
```

## Where things live

| Need | Location |
|------|----------|
| Add a new backend feature | New slice under `backend/src/naruszenia/slices/<name>/` |
| Add a new frontend feature | New feature under `frontend/src/features/<name>/` |
| Modify shared types between FE/BE | Define source-of-truth in backend Pydantic schema; export TypeScript via `openapi-typescript` (planned) |
| Add a Settings field | `backend/src/naruszenia/kernel/identity/config.py` and `backend/.env.example` |
| Add a domain event | `backend/src/naruszenia/kernel/shared_kernel/events.py` (cross-slice) or the slice's `domain/events.py` |
| Add a PRD requirement | `docs/prd.md` (assign a new `PRD-###`) and add an acceptance test |
| Add a database migration | `backend/alembic/versions/` (use `alembic revision --autogenerate -m "..."`) |
| Wire a new component | `backend/src/naruszenia/app/composition.py` |
