# /bdd-from-spec <change-name>

Translate Given/When/Then scenarios from an OpenSpec change into executable BDD tests.

## Input

`<change-name>` — directory under `openspec/changes/`. Reads:
- `openspec/changes/<change-name>/specs/*.md` — capability specs with Gherkin scenarios
- `openspec/changes/<change-name>/proposal.md` — for context
- `docs/prd.md` — to validate `@PRD-###` tags resolve

## Behaviour

For each scenario in each spec file:

1. Identify the side (backend, frontend, or both) from the spec frontmatter (`side: backend|frontend|both`).
2. Generate a `.feature` file:
   - Backend: `backend/tests/bdd/features/<capability>.feature`
   - Frontend: `frontend/src/features/<feature>/__tests__/<capability>.feature`
3. Generate step-definition stubs:
   - Backend: `backend/tests/bdd/steps/<capability>_steps.py` using `pytest-bdd` (`@given`, `@when`, `@then` decorators).
   - Frontend: matching `.steps.ts` file using `@amiceli/vitest-cucumber`.
4. Each step body raises `NotImplementedError("step not implemented yet")` initially. The slice-builder fills the bodies in.
5. Tag every scenario with `@PRD-###` from the spec's "Covers" line.

## Verification

After generation:
- Backend: `cd backend && uv run pytest -m bdd --collect-only` — must see all scenarios collected (not yet passing).
- Frontend: `cd frontend && npm run test -- --run` — same; collected, not passing.

## Output to user

Brief summary:

| Side | Capability | Feature file | Step file | Scenarios | PRDs covered |
|---|---|---|---|---|---|

If a scenario references an unknown PRD-### (not in `docs/prd.md`), STOP and ask whether to add the PRD or fix the tag.
