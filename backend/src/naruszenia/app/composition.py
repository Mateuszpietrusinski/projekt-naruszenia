"""Composition root.

This is the ONLY module that may import from every slice and the kernel. As
new slices land, they are wired here — and only here. Slices remain
mutually unaware.

Initial scaffolding: only kernel infrastructure is built. Slices will be
added through OpenSpec changes (``slice-incident-intake``, ``slice-auth``,
etc.). Each change appends a ``_wire_<slice>(app, ...)`` call below.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from naruszenia.kernel.identity.config import Settings
from naruszenia.kernel.persistence import create_engine, create_session_factory
from naruszenia.kernel.security import JwtConfig, JwtIssuer
from naruszenia.kernel.shared_kernel import EventBus


@dataclass(frozen=True)
class AppContext:
    """Everything the FastAPI app factory needs to register routers + lifespan."""

    settings: Settings
    engine: AsyncEngine
    session_factory: async_sessionmaker[AsyncSession]
    event_bus: EventBus
    jwt_issuer: JwtIssuer


def build_context(settings: Settings) -> AppContext:
    """Construct the application context from settings.

    Steps:
        1. Build the async SQLAlchemy engine and session factory.
        2. Build the JWT issuer.
        3. Build the in-process event bus.
        4. (Future) Wire slices: each slice exposes a ``register(app, deps)``
           function that returns the slice's HTTP router. Composition mounts
           the router and subscribes the slice's handlers to bus events.
    """
    engine = create_engine(settings)
    session_factory = create_session_factory(engine)
    jwt_issuer = JwtIssuer(
        config=JwtConfig(
            secret=settings.jwt_secret.get_secret_value(),
            access_ttl_minutes=settings.jwt_access_token_ttl_minutes,
            refresh_ttl_days=settings.jwt_refresh_token_ttl_days,
        )
    )
    event_bus = EventBus()

    return AppContext(
        settings=settings,
        engine=engine,
        session_factory=session_factory,
        event_bus=event_bus,
        jwt_issuer=jwt_issuer,
    )
