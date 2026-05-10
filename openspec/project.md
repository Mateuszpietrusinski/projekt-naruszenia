# OpenSpec Project Context — projekt-naruszenia

## Project

**System zgłaszania naruszeń bezpieczeństwa danych** — projekt zaliczeniowy AHE Łódź (Temat 16, Grupa 11). Web application that lets a small organization document personal-data breaches under GDPR Art. 33 / 34.

Authors: Mateusz Pietrusiński (167028) · Arleta Jędrzejczak (166998)
Deadline: 2026-06-24

## Architecture (one paragraph)

Monorepo with two deployables. **Backend** is a FastAPI modular monolith with vertical slices, hexagonal-per-slice (`domain/`, `application/`, `adapters/`), composition over inheritance, ports as `typing.Protocol`. The composition root in `backend/src/naruszenia/app/composition.py` is the only place that imports across slices and kernel. **Frontend** is a React 18 + Vite + TypeScript SPA with feature-sliced layout (`features/`, `shared/`, `pages/`, `routes/`). ESLint and import-linter enforce the dependency rules.

## Stack

- Python 3.12 · FastAPI · SQLAlchemy 2 (async) · Alembic · Pydantic v2 · uv
- React 18 · Vite · TypeScript (strict) · React Router · React Hook Form · Zod · TanStack Query · Tailwind · shadcn/ui
- PostgreSQL 16 · docker-compose
- pytest (markers: architecture, integration, acceptance) · import-linter · ruff · mypy
- Vitest · React Testing Library · ESLint · Prettier

## Hard rules

- Composition over inheritance, ALWAYS. Allowlist: `Protocol`, `Enum`, `NamedTuple`, frozen dataclass, `pydantic.BaseModel`, `Exception` subclass.
- Backend slices may NOT import each other or `naruszenia.app`. Kernel may NOT import slices or `naruszenia.app`. Domain layer is pure (no I/O).
- Frontend features may NOT import each other. `shared/` may NOT depend on features.
- Pydantic `Settings` (`kernel/identity/config.py`) is the ONLY module that reads `os.environ`.

## How OpenSpec is used here

Each non-trivial change is a directory under `openspec/changes/<change-name>/` containing `proposal.md`, `design.md`, `specs/`, and `tasks.md`. Implementation happens through `/opsx:apply <change-name>` which dispatches the appropriate subagent (`slice-builder`, `kernel-builder`, `frontend-feature-builder`).

Initial change roadmap:

| Order | Change name | Layer | Subagent |
|---|---|---|---|
| 1 | `kernel-foundation` | kernel | kernel-builder |
| 2 | `slice-incident-intake` | backend | slice-builder |
| 3 | `slice-auth` | backend | slice-builder |
| 4 | `slice-admin-review` | backend | slice-builder |
| 5 | `slice-attachments` | backend | slice-builder |
| 6 | `slice-audit-log` | backend | slice-builder |
| 7 | `slice-export` | backend | slice-builder |
| 8 | `frontend-public-form` | frontend | frontend-feature-builder |
| 9 | `frontend-admin-panel` | frontend | frontend-feature-builder |
| 10 | `app-composition` | composition root | (no subagent — manual) |

## Key references

- [`CLAUDE.md`](../CLAUDE.md) — entry point
- [`docs/prd.md`](../docs/prd.md) — PRD-### catalog
- [`docs/architecture.md`](../docs/architecture.md) — diagrams + dependency rules
- [`docs/conventions.md`](../docs/conventions.md) — Python + TS idioms
- [`docs/testing-strategy.md`](../docs/testing-strategy.md) — five-layer testing

## Out of scope

- Multi-tenant deployment
- ePUAP / Profile Zaufany integration
- Production-grade observability (Sentry, OpenTelemetry — nice-to-have, not required)
- SOC 2 evidence collection
