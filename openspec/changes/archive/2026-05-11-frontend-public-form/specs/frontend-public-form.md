---
side: frontend
change: frontend-public-form
pointer: ./frontend-public-form/spec.md
covers:
  - PRD-001
  - PRD-002
  - PRD-004
  - PRD-005
  - PRD-022
  - PRD-024
  - PRD-029
  - PRD-030
  - PRD-031
  - PRD-032
  - PRD-033
  - PRD-034
---

# Capability: frontend-public-form

The authoritative requirement / scenario list for this capability lives at
[`./frontend-public-form/spec.md`](./frontend-public-form/spec.md).

That file uses the OpenSpec `## ADDED Requirements` + `### Requirement:` +
`#### Scenario:` (WHEN/THEN) layout enforced by `openspec validate`. Each
scenario is tagged inline with `@PRD-### @frontend` so the BDD translator
(`/bdd-from-spec frontend-public-form`) can emit a `vitest-cucumber`
`.feature` file under
`frontend/src/features/incident-form/__tests__/incident-form.feature`
preserving the PRD traceability.

This index file exists solely so that human readers landing in the
`specs/` directory have a flat capability list (mirroring the archived
`slice-admin-review` style). The CLI validator and the implementation
tooling read `./frontend-public-form/spec.md`, not this file.
