# Parallelism Plan — kto robi co i kiedy

This document maps every OpenSpec change to:
- the **subagent** that implements it
- the **other changes it depends on** (must finish first)
- the **other changes it can run in parallel with**

The goal is to maximise throughput by fanning out work across specialised agents while keeping the integration story coherent.

## Subagent → scope reminder

| Subagent | Scope | Cannot touch |
|---|---|---|
| `kernel-builder` | `backend/src/naruszenia/kernel/**`, `backend/tests/kernel/**` | slices, app, frontend |
| `slice-builder` | `backend/src/naruszenia/slices/<name>/**`, `backend/tests/slices/<name>/**`, `backend/alembic/versions/` | other slices, kernel internals (only consumes), `app/composition.py`, frontend |
| `frontend-feature-builder` | `frontend/src/features/<name>/**`, `frontend/src/routes/AppRoutes.tsx` (route entry only) | other features, backend |
| `architecture-tester` | read-only | nothing (it doesn't write) |
| `prd-keeper` | `docs/prd.md`, `backend/tests/acceptance/test_*.py` | source code |

## Dependency graph

```
                ┌─────────────────────┐
                │  kernel-foundation  │
                └──────────┬──────────┘
                           │
            ┌──────────────┼──────────────┐
            ▼              ▼              ▼
   ┌─────────────────┐ ┌──────────┐ ┌─────────────────┐
   │ slice-incident- │ │slice-auth│ │ slice-attachments
   │     intake      │ └────┬─────┘ │    (LATER)      │
   └────────┬────────┘      │       └─────────────────┘
            │               │
            │               ▼
            │     ┌────────────────────┐
            │     │ slice-admin-review │
            │     └─────────┬──────────┘
            │               │
            ▼               ▼
   ┌────────────────────────────────────┐
   │  frontend-public-form              │  ← consumes incident-intake API
   └────────────────────────────────────┘
   ┌────────────────────────────────────┐
   │  frontend-admin-panel              │  ← consumes auth + admin-review APIs
   └────────────────────────────────────┘
                           │
                           ▼
                ┌─────────────────────┐
                │   slice-audit-log   │
                ├─────────────────────┤
                │   slice-export      │
                └──────────┬──────────┘
                           ▼
                ┌─────────────────────┐
                │   app-composition   │
                └──────────┬──────────┘
                           ▼
                ┌─────────────────────┐
                │ end-to-end-tracer   │
                └─────────────────────┘
```

## Wave-based execution plan

### Wave 0 — Foundation (DONE)

| Change | Agent | Status |
|---|---|---|
| `scaffold-monorepo` (this commit) | manual / fork | ✅ done |
| `harden-foundation` (BDD + pre-commit + Context7 + research-bound PRD) | manual / fork | ✅ done |

### Wave 1 — Kernel (1 agent, sequential)

| Change | Agent | Parallel-safe with |
|---|---|---|
| `kernel-foundation` | `kernel-builder` | (none — everything below depends on it) |

### Wave 2 — First-tier slices (3 agents, fully parallel)

After `kernel-foundation` lands, three slices can be implemented simultaneously:

| Change | Agent | Why parallel-safe |
|---|---|---|
| `slice-incident-intake` | `slice-builder` | only touches `slices/incident_intake/` and one Alembic migration |
| `slice-auth` | `slice-builder` (separate fork) | only touches `slices/auth/` and one Alembic migration |
| `slice-attachments` | `slice-builder` (separate fork) | only touches `slices/attachments/` and one Alembic migration |

Each fork uses its own working set; no cross-talk needed because slices may not import each other anyway.

### Wave 3 — Second-tier slices (2 agents, fully parallel)

Depends on Wave 2 — the admin-review slice consumes the data shape produced by `slice-incident-intake` (via its own narrow Protocol), and `slice-audit-log` consumes events from every Wave 2 slice.

| Change | Agent | Depends on | Parallel-safe with |
|---|---|---|---|
| `slice-admin-review` | `slice-builder` | incident-intake, auth | audit-log |
| `slice-audit-log` | `slice-builder` | (kernel only) | admin-review |

### Wave 4 — Frontend (2 agents, fully parallel)

| Change | Agent | Depends on |
|---|---|---|
| `frontend-public-form` | `frontend-feature-builder` | slice-incident-intake (consumes its OpenAPI) |
| `frontend-admin-panel` | `frontend-feature-builder` (separate fork) | slice-auth + slice-admin-review (consumes both) |

Both features can be developed simultaneously; they live in different folders under `frontend/src/features/` and may not import each other anyway.

### Wave 5 — Export + final wiring (sequential)

| Change | Agent | Depends on |
|---|---|---|
| `slice-export` | `slice-builder` | admin-review (reads the same data shape) |
| `app-composition` | manual / fork | every slice above |
| `end-to-end-tracer` | manual / fork | app-composition (final smoke flow) |

## Maximum concurrency

The largest fan-out is **Wave 2 (3 parallel slice-builder forks)**, followed by **Wave 4 (2 parallel frontend-feature-builder forks)**. With this plan:

- Wave 1: 1 agent
- Wave 2: 3 agents in parallel
- Wave 3: 2 agents in parallel
- Wave 4: 2 agents in parallel
- Wave 5: 2 agents sequential

If wall-clock time is the bottleneck, Wave 2 + Wave 4 each cut the critical path by ~3x and ~2x respectively versus serialising.

## Rules for safe parallelism

1. **Slice independence is enforced architecturally.** Two `slice-builder` forks running concurrently CANNOT step on each other's code because each touches its own `slices/<name>/` directory and one Alembic migration named after its slice. The arch tests + import-linter catch any accidental cross-talk.

2. **Composition root is sacred.** No fork edits `backend/src/naruszenia/app/composition.py`. That's the `app-composition` change at the end. Slices expose a stable Protocol surface that composition consumes later.

3. **PRD-### is the integration point.** Every fork references `docs/prd.md`. `prd-keeper` adds new IDs in serial sessions to avoid merge conflicts on the PRD file itself. Acceptance tests added in parallel are fine because each slice has its own test directory.

4. **Migrations don't conflict** because each slice's migration creates only its own table(s). If two slices need to add a column to a shared table, that's a sign the column belongs in the kernel.

5. **The `architecture-tester` agent runs after every wave.** Even one violation blocks the next wave from starting. Use `/run-arch-tests` between waves.

## When NOT to parallelise

- A change that touches `backend/src/naruszenia/app/composition.py` MUST run alone — only the composition root may import across slices.
- A change that adds a new kernel module MUST run alone (Wave 1) — slices depend on a stable kernel API.
- A change to `docs/conventions.md` or `docs/architecture.md` SHOULD run alone — global rule changes affect every fork.
