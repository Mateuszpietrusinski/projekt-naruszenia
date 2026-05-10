"""Integration-style tests for ``SqlalchemyAuditLog``.

We do NOT spin up Postgres; we use ``unittest.mock.AsyncMock`` for the session
and assert that ``append`` issues exactly one ``execute`` call and that errors
propagate. A real-DB integration test belongs in
``tests/integration/`` once Postgres is wired in CI.
"""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from sqlalchemy.exc import SQLAlchemyError

from naruszenia.kernel.observability.audit_event import AuditEntry, AuditEventType
from naruszenia.kernel.observability.sqlalchemy_audit_log import SqlalchemyAuditLog


@pytest.mark.asyncio
async def test_append_executes_once_against_session() -> None:
    session = AsyncMock()
    log = SqlalchemyAuditLog(session=session)
    entry = AuditEntry(event_type=AuditEventType.INCIDENT_CREATED)

    await log.append(entry)

    assert session.execute.await_count == 1


@pytest.mark.asyncio
async def test_broken_session_propagates_sqlalchemy_error() -> None:
    session = AsyncMock()
    session.execute.side_effect = SQLAlchemyError("connection lost")
    log = SqlalchemyAuditLog(session=session)
    entry = AuditEntry(event_type=AuditEventType.ADMIN_LOGIN_FAILED)

    with pytest.raises(SQLAlchemyError, match="connection lost"):
        await log.append(entry)
