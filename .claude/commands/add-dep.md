# /add-dep <library> [--frontend|--backend]

Add a Python or npm dependency the **right way**: resolve current state via Context7 MCP, then update `pyproject.toml` (backend) or `package.json` (frontend).

## Why

Training cutoffs lag library releases by weeks-to-months. Without Context7 we copy stale APIs, miss CVE patches, and pin versions that no longer exist. **Never guess a version.**

## Steps

1. **Resolve the library id** via `mcp__context7__resolve-library-id` with the user-supplied name (e.g. `pytest-bdd`, `react-hook-form`). If multiple candidates appear, pick by:
   - exact name match
   - high source reputation (preferring official org)
   - high snippet count (= active community)
   - matching the runtime (Python vs JS)

2. **Query current docs** via `mcp__context7__query-docs`. Ask:
   - "What is the latest stable version as of today?"
   - "What's the recommended install + minimal example for `<our use case>`?"
   - "What changed since the last major version (breaking changes)?"

3. **Decide the target version.** Default: latest stable. Pin in `>=X.Y` form so we benefit from patch releases. Use `~=X.Y.0` only when there's a known incompatibility above `X.Y`.

4. **Update the manifest:**
   - Backend: edit `backend/pyproject.toml`, add to `[project] dependencies` or `[dependency-groups] dev`. Run `uv lock && uv sync`.
   - Frontend: edit `frontend/package.json`. Run `npm install`.

5. **Verify the install:**
   - Backend: `cd backend && uv run pytest -m architecture && uv run mypy --strict src/`
   - Frontend: `cd frontend && npm run typecheck`

6. **Document the rationale.** In the commit message:
   - "Added `<lib>@<ver>` for `<purpose>`."
   - "Context7 confirmed latest stable is `<ver>` (resolved id `<id>`)."
   - "Breaking changes vs prior version: `<list or 'none'>`."

## Refusal cases

- If Context7 cannot resolve the library: STOP and ask the user. Do not guess.
- If Context7 reports the library is deprecated/unmaintained: STOP and propose alternatives.
- If the library license is incompatible with our use (educational project, not closed-source) — surface it.

## Output to user

Brief table:

| Field | Value |
|---|---|
| Library | name@version |
| Context7 id | resolved id |
| Side | backend / frontend |
| Purpose | one sentence |
| Breaking changes | none / list |
| Files changed | pyproject.toml + uv.lock OR package.json + package-lock.json |
| Verification | mypy / typecheck output |
