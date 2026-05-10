"""SQLAlchemy engine + session factory.

Slices receive a session via dependency injection in adapters. The kernel
does NOT define ``BaseRepository`` or any repository abstract class — each
slice declares its own narrow ``Repository`` Protocol.
"""

from naruszenia.kernel.persistence.engine import create_engine, create_session_factory

__all__ = ["create_engine", "create_session_factory"]
