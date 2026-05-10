# /build-slice <name>

Dispatches `slice-builder` scoped to backend slice `<name>`.

## Preflight

- Confirm `<name>` is a valid slug (kebab-case → snake_case conversion: `incident-intake` → `incident_intake`).
- Confirm an OpenSpec change exists at `openspec/changes/<change-with-slice>/`.
- Confirm the slice doesn't already exist at `backend/src/naruszenia/slices/<name>/`.

## Dispatch

Launch `slice-builder` with these directives:

> Implement backend slice `<name>` end-to-end following the hexagonal pattern. Read CLAUDE.md, docs/architecture.md, docs/conventions.md, docs/testing-strategy.md, and the OpenSpec change at `openspec/changes/<change-name>/` first. Build domain → application (ports + use cases) → adapters (driven repos + driving HTTP router). Add unit, application, integration, and acceptance tests. Update OpenSpec `tasks.md` checkboxes. Verify with arch tests + import-linter + mypy + ruff. Do NOT edit `app/composition.py`.

## On completion

Summarize:
- New slice path
- Use cases exposed (driving Protocol callables)
- Driven ports declared
- PRD-### covered
- Test counts (unit / integration / acceptance)
- All-green status of arch tests
