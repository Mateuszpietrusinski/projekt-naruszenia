"""FastAPI app factory.

Run with::

    uv run uvicorn naruszenia.app.main:app --reload

The factory builds an :class:`AppContext` from settings, registers
middleware (CORS + security headers + optional slowapi), and mounts every
slice's HTTP router through :mod:`naruszenia.app.wiring`. The engine is
disposed on shutdown via the ``lifespan`` context manager.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from naruszenia.app.composition import AppContext, build_context
from naruszenia.app.wiring import (
    wire_admin_review,
    wire_attachments,
    wire_audit_log,
    wire_auth,
    wire_export,
    wire_intake,
)
from naruszenia.kernel.identity.config import Settings, get_settings
from naruszenia.kernel.security.headers import add_security_headers


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Dispose the SQLAlchemy engine on shutdown."""
    try:
        yield
    finally:
        ctx: AppContext = app.state.ctx
        await ctx.engine.dispose()


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and return the assembled FastAPI app.

    Args:
        settings: Optional :class:`Settings` instance. ``None`` resolves the
            cached process-wide instance from :func:`get_settings`.

    Returns:
        A FastAPI app with every slice's router mounted, middleware
        registered, and lifespan attached for engine disposal.
    """
    settings = settings or get_settings()
    _configure_logging(settings)

    context = build_context(settings)

    app = FastAPI(
        title="naruszenia — System zgłaszania naruszeń",
        version="0.1.0",
        lifespan=_lifespan,
    )
    app.state.ctx = context

    # Security headers + CORS first so they wrap every response.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allow_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )
    _register_security_middleware(app, settings)

    # slowapi limiter (production only). Wire BEFORE routes so the limiter
    # decorators (set inside slices) can resolve ``app.state.limiter``.
    if context.rate_limiter is not None:
        from slowapi.middleware import SlowAPIMiddleware

        app.state.limiter = context.rate_limiter
        app.add_middleware(SlowAPIMiddleware)

    @app.get("/health")
    def health() -> dict[str, str]:
        """Return a liveness probe payload."""
        return {"status": "ok", "env": settings.naruszenia_env.value}

    _register_routers(app, context)
    return app


def _register_routers(app: FastAPI, context: AppContext) -> None:
    """Mount every slice's HTTP router via the wiring helpers."""
    wire_intake(app, context)
    wire_auth(app, context)
    wire_admin_review(app, context)
    wire_audit_log(app, context)
    wire_attachments(app, context)
    wire_export(app, context)


def _register_security_middleware(app: FastAPI, settings: Settings) -> None:
    """Add the kernel security-headers middleware to ``app``.

    :func:`add_security_headers` returns a Starlette ``Middleware`` wrapping
    the desired headers; FastAPI accepts the underlying middleware class +
    kwargs via ``add_middleware``.
    """
    middleware: Any = add_security_headers(settings)
    app.add_middleware(middleware.cls, **middleware.kwargs)


def _configure_logging(settings: Settings) -> None:
    """Set the root logger level based on environment."""
    level = logging.INFO if settings.is_production else logging.WARNING
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


app = create_app()
