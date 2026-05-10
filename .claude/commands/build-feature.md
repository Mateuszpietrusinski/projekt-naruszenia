# /build-feature <name>

Dispatches `frontend-feature-builder` scoped to frontend feature `<name>`.

## Preflight

- Confirm `<name>` is kebab-case.
- Confirm the OpenSpec change exists.
- Confirm the feature doesn't already exist at `frontend/src/features/<name>/`.
- Confirm the relevant backend slice ships (or is about to ship) the API the feature consumes.

## Dispatch

Launch `frontend-feature-builder` with these directives:

> Implement frontend feature `<name>` end-to-end. Read CLAUDE.md, docs/architecture.md (frontend section), docs/conventions.md, the OpenSpec change, the backend OpenAPI at /docs, and existing `frontend/src/shared/`. Build Zod schemas → API client wrapper → components + hooks → Vitest tests → route entry. Verify with `npm run typecheck && npm run lint && npm run test -- --run`. Update OpenSpec `tasks.md`.

## On completion

Summarize:
- New feature path
- Components added
- Routes wired (with the comment block in `routes/AppRoutes.tsx`)
- Any new `shared/` additions (with rationale)
- Test counts and pass status
