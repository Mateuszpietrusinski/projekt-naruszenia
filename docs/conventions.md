# Conventions

Idiom catalog and forbidden patterns. The architectural test suite + ruff + mypy + pre-commit enforce most of these — a violation fails CI.

## Mandatory: type hints + docstrings

Every Python function and class in `backend/src/` MUST have:

1. **Full type annotations on signature** — every parameter typed, return type explicit (use `None` for procedures, never bare). `mypy --strict` enforces; CI rejects untyped code.
2. **A docstring** stating the *responsibility* of the function/class — what it owns, not what each line does. One paragraph is fine; the goal is "a new contributor reading the docstring understands why this exists".

Enforced by `ruff D` (pydocstyle) on `src/`. Tests are exempt from `D` rules (test names already describe behavior).

WRONG:

```python
def submit(req):
    incident = Incident(req.description, req.email)
    return repo.save(incident)
```

RIGHT:

```python
def submit_incident(request: NewIncidentRequest, repo: IncidentRepository) -> Incident:
    """Persist a new breach report and return the stored entity.

    Generates a `public_id`, marks the report as `submitted`, and writes one
    `audit_event` in the same transaction. The reporter's IP is stored verbatim
    here; anonymisation happens later via the scheduled job in
    ``slices.audit_log``.
    """
    incident = Incident.from_request(request)
    return repo.save(incident)
```

Class docstrings describe what the class is responsible for and how it composes:

```python
@dataclass(frozen=True)
class JwtIssuer:
    """Issues short-lived access tokens and longer-lived refresh tokens.

    Composed (not inherited): hold a ``JwtConfig`` and expose ``issue_access`` /
    ``issue_refresh``. No subclass hierarchy. Token verification lives in
    ``decode_token`` (free function) so callers do not need an issuer instance
    just to read claims.
    """
    config: JwtConfig
```

## Mandatory: Context7 MCP for every dependency change

Before adding, removing, or upgrading ANY Python or npm package — always — use the Context7 MCP server to confirm the latest stable version, current API, and any migration notes. Three steps:

1. `mcp__context7__resolve-library-id` with the library name (e.g. "fastapi", "react-hook-form").
2. Pick the best match by source reputation, code-snippet count, version specificity.
3. `mcp__context7__query-docs` with the matched id and a precise question (e.g. "what's the latest stable version + breaking changes vs 0.115" or "current recommended setup for async testing").

Then update `pyproject.toml` (backend) or `package.json` (frontend) with the resolved version and run `uv sync` / `npm install`. Document the rationale in the commit message.

The `/add-dep <library>` slash command wraps this workflow.

WHY: training cutoffs lag behind library releases by weeks-to-months. Without Context7 we copy stale APIs, miss security fixes, and pin versions that no longer exist. This is non-negotiable.

## Inheritance allowlist (Python)

## Inheritance allowlist (Python)

You may subclass ONLY:

| Class | When |
|---|---|
| `typing.Protocol` | Defining a port (driving or driven) |
| `enum.Enum`, `enum.StrEnum`, `enum.IntEnum` | A closed set of values |
| `typing.NamedTuple` | A pure record (rare; prefer frozen dataclass) |
| `dataclasses.dataclass(frozen=True)` | An immutable value object |
| `pydantic.BaseModel` | Schema for HTTP/DB boundary |
| `Exception` and its subclasses | Domain errors |

Everything else is **composition**. If you find yourself writing `class Foo(Bar):` for code reuse — stop. The arch test will fail you on the next CI run.

### Forbidden patterns

```python
# WRONG: code-reuse inheritance
class Service:
    def log(self): ...

class IncidentService(Service):
    def submit(self): self.log()
```

```python
# RIGHT: composition
@dataclass(frozen=True)
class Logger:
    sink: LogSink
    def log(self, msg: str) -> None: ...

@dataclass(frozen=True)
class IncidentService:
    logger: Logger
    repo: IncidentRepository
    def submit(self, dto: NewIncident) -> Incident:
        self.logger.log(...)
        return self.repo.save(...)
```

```python
# WRONG: abc.ABC for ports
class IncidentRepository(abc.ABC):
    @abc.abstractmethod
    def save(self, i: Incident) -> None: ...
```

```python
# RIGHT: typing.Protocol for ports
class IncidentRepository(Protocol):
    def save(self, i: Incident) -> None: ...
```

## "Different kinds" are configurations, not subclasses

WRONG:

```python
class AnonymousIncident(Incident): ...
class IdentifiedIncident(Incident): ...
```

RIGHT:

```python
@dataclass(frozen=True)
class Incident:
    is_anonymous: bool
    reporter: Reporter | None  # None when is_anonymous
    ...
```

A "kind" is a *value*, not a *type*. The factory function decides the configuration.

## Ports — Interface Segregation

Each slice declares its OWN narrow Protocols. Do NOT reuse another slice's port.

WRONG:

```python
# slices/admin_review/application/ports/driven.py
from naruszenia.slices.intake.application.ports.driven import IncidentRepository  # ← cross-slice import
```

RIGHT:

```python
# slices/admin_review/application/ports/driven.py
class IncidentReader(Protocol):  # narrow port owned by admin_review
    def list(self, filter: ListFilter) -> list[IncidentSummary]: ...
    def get(self, id: IncidentId) -> IncidentDetail | None: ...
```

The two slices may end up backed by the same SQLAlchemy table — that's fine. Each slice declares the Protocol shape it needs; adapters in `composition.py` wire them to the same underlying storage.

## Cross-cutting concerns are decorators, not base classes

```python
# WRONG: base class
class AuditedRepository(BaseRepository):
    def save(self, x): ...
```

```python
# RIGHT: decorator
def audited(repo: T, audit_log: AuditLog) -> T:
    """Wrap repo so every write call also writes an audit_event."""
    ...
```

Or middleware (FastAPI), or a contextvar-based span. Never inheritance.

## Configuration access

Only `kernel.identity.config.Settings` reads `os.environ`. Everything else receives what it needs via `composition.py`.

```python
# WRONG: slice reads env directly
import os
DATABASE_URL = os.environ["DATABASE_URL"]
```

```python
# RIGHT: composition root passes a value object
@dataclass(frozen=True)
class IntakeConfig:
    rate_limit_per_minute: int

# composition.py:
intake_config = IntakeConfig(rate_limit_per_minute=settings.intake_rate_limit)
make_submit_incident(config=intake_config, ...)
```

## Frontend conventions

### TypeScript

- Strict mode (`"strict": true`). No `any` outside `shared/types/external.d.ts`.
- Prefer `type` over `interface` except when extending third-party types.
- Function components only. No class components.
- No HOCs for code reuse — use hooks.

### Forms

- Always React Hook Form + Zod resolver. Zod schema is the single source of truth.
- Schema lives in `features/<name>/schemas/`.

### State

- Server state: TanStack Query — never hand-rolled `useEffect + fetch`.
- Local UI state: `useState` / `useReducer`. No global store unless absolutely necessary.

### Cross-feature

- Features do NOT import each other. Period.
- If two features need the same component, hoist it to `shared/ui/`.
- If two features need the same type, hoist it to `shared/types/`.

## Naming

| Thing | Convention | Example |
|---|---|---|
| Backend slice | snake_case | `incident_intake` |
| Frontend feature | kebab-case | `incident-form` |
| Python module | snake_case | `submit_incident.py` |
| Python class | PascalCase | `IncidentSubmitted` |
| TypeScript component | PascalCase | `IncidentForm.tsx` |
| TypeScript hook | camelCase, prefix `use` | `useIncident.ts` |
| Zod schema | PascalCase + `Schema` suffix | `IncidentReportSchema` |
| Pydantic schema | PascalCase + `Request`/`Response` suffix | `IncidentCreateRequest` |
| Domain event | past tense, PascalCase | `IncidentSubmitted` |
| Use case | imperative verb phrase | `make_submit_incident` (factory) returns `SubmitIncident` callable |
| Port | descriptive noun, no prefix | `IncidentRepository` (NOT `IIncidentRepository`) |

## Comments

Default: write none. Only add a comment when the WHY is non-obvious. Don't restate WHAT — well-named identifiers do that. Don't reference the current task or PR — that belongs in commit messages.

## Alembic migrations across parallel slices

Each slice owns its own Alembic revision file under `backend/alembic/versions/`. When two or more OpenSpec changes are built in parallel and later merged into `main`, every branch contributes a revision whose `down_revision` points at whatever was head when that branch started — so the merge commit lands a repo with multiple Alembic heads, and `alembic upgrade head` (singular) fails with `Multiple head revisions are present`.

**Rule:** any OpenSpec change that merges two or more slice branches MUST include a task that runs `alembic merge heads -m "<short_label>"` and commits the resulting empty merge revision. Composition-style changes (the ones that wire several slices into `composition.py`) are the canonical place for this task.

The merge revision is empty (`upgrade`/`downgrade` are `pass`) — it only re-links the migration graph. Multiple **roots** (revisions with `down_revision = None`) are fine and remain in place; only the heads are unified.
