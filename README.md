# projekt-naruszenia

System zgłaszania naruszeń bezpieczeństwa danych — projekt zaliczeniowy AHE Łódź (Temat 16, Grupa 11).

> Aplikacja webowa dla małych/średnich organizacji do dokumentowania i zarządzania zgłoszeniami naruszeń ochrony danych osobowych zgodnie z RODO (art. 33, 34).

**Autorzy:** Mateusz Pietrusiński (167028) · Arleta Jędrzejczak (166998)
**Deadline:** 2026-06-24
**Stack:** FastAPI · PostgreSQL · React 18 · TypeScript · Vite · Tailwind

## Quick start

```bash
make bootstrap        # installs uv (backend) + npm (frontend)
make up               # docker compose up -d (postgres)
make dev              # runs backend + frontend dev servers in parallel
```

Then open:
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API docs: http://localhost:8000/docs

## Repository layout

```
projekt-naruszenia/
├── backend/         FastAPI modular monolith (Python 3.12, uv)
│   ├── src/naruszenia/
│   │   ├── kernel/      shared infrastructure (config, persistence, security)
│   │   ├── slices/      vertical slices, one per capability (hexagonal)
│   │   └── app/         composition root + FastAPI entry point
│   ├── tests/
│   │   ├── architecture/    enforced architectural rules (import-linter + AST)
│   │   ├── unit/            domain + application unit tests
│   │   ├── integration/     adapter integration tests (real DB)
│   │   └── acceptance/      PRD-traced acceptance tests
│   └── alembic/         database migrations
├── frontend/        React 18 SPA (Vite + TypeScript)
│   └── src/
│       ├── features/    feature-sliced UI capabilities
│       ├── shared/      cross-feature primitives (UI kit, API client)
│       ├── pages/       route-level page composition
│       └── routes/      route table
├── docs/            PRD, architecture, conventions, testing strategy
├── openspec/        OpenSpec changes — proposals, design, specs, tasks
└── .claude/         Claude Code project agents + slash commands
```

## Key documents

- [CLAUDE.md](CLAUDE.md) — entry point for AI/human contributors
- [docs/prd.md](docs/prd.md) — product requirements (PRD-###) with traceability
- [docs/architecture.md](docs/architecture.md) — diagrams + dependency rules
- [docs/conventions.md](docs/conventions.md) — Python/React idioms, traps, allowlist
- [docs/testing-strategy.md](docs/testing-strategy.md) — five-layer testing strategy
- [openspec/project.md](openspec/project.md) — OpenSpec project context

## License

Educational use only. Not for production.
