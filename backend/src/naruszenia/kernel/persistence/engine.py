"""Async engine + session factory.

Composition root calls these once and passes the factory to slices.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from naruszenia.kernel.identity.config import Settings


def create_engine(settings: Settings) -> AsyncEngine:
    """Build the async SQLAlchemy engine from settings."""
    return create_async_engine(
        settings.database_url,
        echo=False,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
    )


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Build an async session factory bound to ``engine``."""
    return async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


async def session_dependency(
    factory: async_sessionmaker[AsyncSession],
) -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields a session per request.

    Used by adapters' driving routers. Composed into ``Depends(...)`` by the
    composition root.
    """
    async with factory() as session:
        yield session
