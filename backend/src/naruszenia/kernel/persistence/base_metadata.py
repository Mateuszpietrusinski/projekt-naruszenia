"""Single ``MetaData`` instance shared by every SQLAlchemy mapped table.

Import ``metadata`` from this module in every ORM model file and pass it to
``Table(...)`` or ``DeclarativeBase(metadata=metadata)``. Alembic's ``env.py``
imports ``target_metadata = metadata`` from here for autogenerate to see all
tables at once.

Do NOT import from ``naruszenia.slices`` or ``naruszenia.app`` in this module
— import-linter enforces this.
"""

from __future__ import annotations

from sqlalchemy import MetaData

__all__ = ["metadata"]

metadata: MetaData = MetaData()
"""Single ``MetaData`` instance shared by all ORM-mapped tables across slices."""
