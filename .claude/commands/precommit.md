# /precommit

Run the full pre-commit suite manually before staging a commit. Useful when you want to surface issues without `git commit` actually trying to write a commit object.

## What runs

This is a thin wrapper around `pre-commit run --all-files`, which fires:

**Backend:**
- ruff check
- ruff format --check
- mypy --strict src/
- pytest -m architecture
- lint-imports
- pytest -m "not slow and not integration"

**Frontend:**
- tsc --noEmit
- ESLint (incl. import zone rules)
- vitest --run

**Cross:**
- PRD ↔ acceptance traceability check

## Usage

```bash
/precommit
```

Or directly:

```bash
pre-commit run --all-files
```

## On failure

Report which hook failed and the failing output, then offer:
1. Auto-fixable issues (ruff format, ruff check --fix) — apply and re-run.
2. Logic errors — propose specific fixes; do NOT auto-apply business-logic changes.
3. Test failures — surface the failing test names + assertions; do NOT mark as expected-fail without authorisation.

## Refusal cases

- Never use `--no-verify` to bypass the gate. If a hook is wrong, fix the hook config, don't skip.
- If a hook is genuinely flaky (rare), surface it with reproduction steps and ask the user before disabling.
