"""FastAPI app factory.

Run with::

    uv run uvicorn naruszenia.app.main:app --reload

The factory builds an ``AppContext`` from settings and mounts every slice's
router. As slices land, register them inside ``_register_routers``.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from naruszenia.app.composition import AppContext, build_context
from naruszenia.kernel.identity.config import Settings, get_settings


@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and return the FastAPI app."""
    settings = settings or get_settings()
    _configure_logging(settings)

    context = build_context(settings)

    app = FastAPI(
        title="naruszenia — System zgłaszania naruszeń",
        version="0.1.0",
        lifespan=_lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allow_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "env": settings.naruszenia_env.value}

    _register_routers(app, context)
    return app


def _register_routers(_app: FastAPI, _context: AppContext) -> None:
    """Mount every slice's HTTP router. Empty until slices land."""
    # Each slice will be added here via an OpenSpec change. Example:
    #     from naruszenia.slices.intake.adapters.driving.http import router as intake_router
    #     _app.include_router(intake_router(deps), prefix="/api")


def _configure_logging(settings: Settings) -> None:
    level = logging.INFO if settings.is_production else logging.WARNING
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


app = create_app()
