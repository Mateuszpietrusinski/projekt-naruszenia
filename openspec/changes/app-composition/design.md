# Design: app-composition

## Shape

```
backend/src/naruszenia/app/
├── composition.py       AppContext + build_context()
├── dependencies.py      get_session, require_admin (FastAPI Depends)
├── wiring/
│   ├── __init__.py
│   ├── intake.py        _wire_intake(app, ctx, deps)
│   ├── auth.py
│   ├── admin_review.py
│   ├── audit_log.py
│   └── attachments.py
├── main.py              FastAPI factory + lifespan + middleware
└── cli.py               seed-admin command
```

## AppContext

```python
@dataclass(frozen=True)
class AppContext:
    settings: Settings
    engine: AsyncEngine
    session_factory: async_sessionmaker[AsyncSession]
    event_bus: EventBus
    jwt_issuer: JwtIssuer
    jwt_config: JwtConfig
    rate_limiter: Limiter | None      # None outside production for test simplicity
    file_storage: LocalFileStorage
    mime_validator: MagicMimeValidator
```

`build_context(settings)` constructs everything in order; no slice imports happen here, only kernel primitives and infrastructure libraries.

## Dependencies module

```python
async def get_session(
    factory: async_sessionmaker[AsyncSession] = Depends(...),
) -> AsyncIterator[AsyncSession]:
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise

def make_require_admin(jwt_config: JwtConfig) -> Callable[..., Awaitable[UserId]]:
    bearer = HTTPBearer(auto_error=False)
    async def require_admin(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    ) -> UserId:
        if credentials is None:
            raise HTTPException(401, "missing_or_invalid_token")
        try:
            claims = decode_access(credentials.credentials, jwt_config)
        except jwt.PyJWTError as exc:
            raise HTTPException(401, "invalid_token") from exc
        try:
            return UserId(uuid.UUID(claims.sub))
        except ValueError as exc:
            raise HTTPException(401, "invalid_subject") from exc
    return require_admin
```

Composition root binds `factory` partial via `Depends(lambda: ctx.session_factory)`.

## Wiring pattern (per slice)

Each `wiring/<slice>.py` exports one function:

```python
def _wire_<slice>(app: FastAPI, ctx: AppContext, session_dep, require_admin_dep) -> None:
    # 1. Build driven adapters
    # 2. Build use cases via make_* factories
    # 3. Build HTTP router with the dependencies wired
    # 4. app.include_router(router)
```

Examples:

```python
# wiring/intake.py
def _wire_intake(app, ctx, session_dep, require_admin_dep):
    async def use_case_factory(session = Depends(session_dep)):
        repo = SqlalchemyIncidentRepository(session=session)
        publisher = EventBusPublisher(bus=ctx.event_bus)
        clock = UtcClock()
        return make_submit_incident(repo=repo, events=publisher, clock=clock)
    # router uses Depends(use_case_factory)
    app.include_router(make_incident_router(use_case_factory, IntakeConfig(...), ctx.rate_limiter))
```

Each slice already exposes a typed `XDependencies` or `XConfig` dataclass and a `build_router(deps, ...)` / `make_router(...)` function. The wiring code does ONLY two things: build adapters + thread Depends into the right shape the slice expects.

## Lifespan + scheduler

```python
@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    ctx = build_context(get_settings())
    app.state.ctx = ctx
    _wire_intake(app, ctx, session_dep, require_admin_dep)
    _wire_auth(app, ctx, session_dep)
    _wire_admin_review(app, ctx, session_dep, require_admin_dep)
    _wire_audit_log(app, ctx, session_dep, require_admin_dep)
    _wire_attachments(app, ctx, session_dep, require_admin_dep)
    scheduler = None
    if ctx.settings.is_production:
        scheduler = _start_scheduler(ctx)
    try:
        yield
    finally:
        if scheduler is not None:
            scheduler.shutdown()
        await ctx.engine.dispose()
```

Scheduler uses `apscheduler.schedulers.asyncio.AsyncIOScheduler` if and only if the dep resolves via Context7. **Out of scope for THIS change:** if APScheduler adds risk (new dep, edge cases), document the jobs as "wire later" callable references and skip scheduler. The audit-log slice already exposes `anonymise_old_ips` and `enforce_retention` as plain async callables; composition just attaches them when ready.

Decision: ship without APScheduler. Add a `# TODO: scheduler` comment with the exact attachment point. Composition is shippable; cron-style invocation can be done via host `systemd` timers or external cron in v1.

## seed-admin CLI

```python
# app/cli.py
@app_typer.command()
def seed_admin(email: str, password: str) -> None:
    """Create or update one admin user. Reads no env; reads CLI args only."""
    settings = get_settings()
    engine = create_engine(settings)
    factory = create_session_factory(engine)
    async def _run() -> None:
        async with factory() as session:
            stmt = select(admin_user_table).where(admin_user_table.c.email == email)
            result = await session.execute(stmt)
            existing = result.first()
            hash_ = hash_password(password)
            if existing is None:
                await session.execute(admin_user_table.insert().values(
                    id=uuid.uuid4(), email=email, password_hash=hash_,
                    is_active=True, created_at=datetime.now(tz=UTC),
                ))
            else:
                await session.execute(
                    admin_user_table.update()
                        .where(admin_user_table.c.id == existing.id)
                        .values(password_hash=hash_)
                )
            await session.commit()
    asyncio.run(_run())
```

## Decision log

| # | Question | Decision |
|---|---|---|
| 1 | Per-request session lifetime: via FastAPI Depends or middleware? | FastAPI `Depends` — composes with other deps cleanly, supports nested fixtures in tests. |
| 2 | One `wiring.py` or one file per slice? | One file per slice — easier to amend in isolation; mirrors `slices/<name>/` shape. |
| 3 | Mount admin endpoints under `/api/admin/...`? | No — keep `/api/incidents`, `/api/auth`, `/api/audit-events` per the slices' specs. Admin-ness is at the auth layer, not the URL prefix. |
| 4 | APScheduler in this change? | No — out of scope; ship composition without scheduler; cron-style external invocation is a smaller surface for v1. |
| 5 | Where does `Limiter` middleware get registered? | In `main.py` factory: `app.state.limiter = limiter; app.add_middleware(SlowAPIMiddleware)` — slowapi conventions. |
