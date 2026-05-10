# /run-arch-tests

Runs the architectural guardrails and reports clearly.

## Dispatch

Launch `architecture-tester` with this directive:

> Run `pytest -m architecture` + `lint-imports` in `backend/`, and `npm run lint` (focused on `import/no-restricted-paths`) in `frontend/`. Report failures with file path + rule + one-sentence remediation. Report all-green with totals.

## On completion

Mirror the agent's report verbatim — this command is a thin shell over the agent.
