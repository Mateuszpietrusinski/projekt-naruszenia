"""Composition root.

This is the ONLY module that may import from every slice AND every kernel
module. Slices are mutually unaware; they receive their collaborators here.

``build_context(settings)`` constructs all process-wide infrastructure
(engine, session factory, JWT issuer, event bus, file storage, MIME validator,
optional rate limiter). Slice wiring lives under :mod:`naruszenia.app.wiring`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from naruszenia.kernel.identity.config import Settings
from naruszenia.kernel.persistence import create_engine, create_session_factory
from naruszenia.kernel.security import JwtConfig, JwtIssuer
from naruszenia.kernel.shared_kernel import EventBus
from naruszenia.slices.attachments.adapters.driven.local_file_storage import (
    LocalFileStorage,
)
from naruszenia.slices.attachments.adapters.driven.magic_mime_validator import (
    MagicMimeValidator,
)

__all__ = ["AppContext", "build_context"]


@dataclass(frozen=True)
class AppContext:
    """Everything the FastAPI app factory + slice wiring needs.

    Built once at startup and attached to ``app.state.ctx``. Composed (not
    inherited). Holds infrastructure references but NO use cases — those are
    built per-slice by the wiring modules so they can be re-built per request
    with fresh sessions where required.
    """

    settings: Settings
    engine: AsyncEngine
    session_factory: async_sessionmaker[AsyncSession]
    event_bus: EventBus
    jwt_issuer: JwtIssuer
    jwt_config: JwtConfig
    rate_limiter: Any | None
    file_storage: LocalFileStorage
    mime_validator: MagicMimeValidator


def build_context(settings: Settings) -> AppContext:
    """Construct the application context from ``settings``.

    Builds in dependency order: engine → session factory → JWT → event bus
    → file storage → MIME validator → optional rate limiter. The rate limiter
    is only built in production; development and tests run without it so the
    BDD layer does not need to spin up slowapi.

    Args:
        settings: Validated :class:`Settings` instance from the kernel.

    Returns:
        A frozen :class:`AppContext` ready for slice wiring.
    """
    engine = create_engine(settings)
    session_factory = create_session_factory(engine)
    jwt_config = JwtConfig(
        secret=settings.jwt_secret.get_secret_value(),
        access_ttl_minutes=settings.jwt_access_token_ttl_minutes,
        refresh_ttl_days=settings.jwt_refresh_token_ttl_days,
    )
    jwt_issuer = JwtIssuer(config=jwt_config)
    event_bus = EventBus()
    file_storage = LocalFileStorage(base_dir=settings.attachments_dir)
    mime_validator = MagicMimeValidator()

    # Wire the rate limiter in every environment (chore-quality-pass P1.3 + P1.9).
    # Per-environment rate values come from Settings; dev gets 10x prod limits so
    # manual testing is not impeded but the wiring path itself is exercised.
    from naruszenia.kernel.security.rate_limiter import make_slowapi_limiter

    rate_limiter: Any = make_slowapi_limiter()

    return AppContext(
        settings=settings,
        engine=engine,
        session_factory=session_factory,
        event_bus=event_bus,
        jwt_issuer=jwt_issuer,
        jwt_config=jwt_config,
        rate_limiter=rate_limiter,
        file_storage=file_storage,
        mime_validator=mime_validator,
    )
