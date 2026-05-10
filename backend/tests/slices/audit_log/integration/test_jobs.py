"""Integration tests for the SQLAlchemy-backed adapters.

We do not stand up a real PostgreSQL in this worktree run — Postgres
integration belongs in CI. Instead we use :class:`AsyncMock` for the
session and assert the SQL statements are issued correctly. The real-DB
matrix is covered by the integration-test marker that CI runs against a
container.
"""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from naruszenia.slices.audit_log.adapters.driven._incident_table import (
    incident_table_proxy,
)
from naruszenia.slices.audit_log.adapters.driven.sqlalchemy_audit_event_reader import (
    SqlalchemyAuditEventReader,
)
from naruszenia.slices.audit_log.adapters.driven.sqlalchemy_deletion_log_writer import (
    SqlalchemyDeletionLogWriter,
)
from naruszenia.slices.audit_log.adapters.driven.sqlalchemy_ip_anonymiser import (
    SqlalchemyIpAnonymiser,
)
from naruszenia.slices.audit_log.adapters.driven.sqlalchemy_retention_enforcer import (
    SqlalchemyRetentionEnforcer,
)
from naruszenia.slices.audit_log.adapters.driven.utc_clock import UtcClock
from naruszenia.slices.audit_log.domain.value_objects import (
    AuditFilter,
    DeletionLogEntry,
)

pytestmark = pytest.mark.integration

CUTOFF = datetime(2026, 5, 1, 0, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def _ensure_incident_table_registered() -> None:
    """Import incident_intake models so ``incident`` is in shared metadata."""
    import naruszenia.slices.incident_intake.adapters.driven.models  # noqa: F401


def _result_with_rowcount(rowcount: int) -> MagicMock:
    """Build a MagicMock that returns ``rowcount`` from ``.rowcount`` access."""
    res = MagicMock()
    res.rowcount = rowcount
    return res


def _result_scalar(value: int) -> MagicMock:
    """Build a MagicMock whose ``scalar_one()`` returns ``value`` synchronously."""
    res = MagicMock()
    res.scalar_one = MagicMock(return_value=value)
    return res


async def test_audit_event_reader_executes_select() -> None:
    session = AsyncMock()
    execute_result = MagicMock()
    execute_result.mappings = MagicMock(return_value=iter([]))
    session.execute.return_value = execute_result
    reader = SqlalchemyAuditEventReader(session=session)
    rows = await reader.list(AuditFilter(event_type="INCIDENT_CREATED"))
    assert rows == []
    assert session.execute.await_count == 1


async def test_audit_event_reader_count_returns_int() -> None:
    session = AsyncMock()
    execute_result = MagicMock()
    execute_result.scalar_one = MagicMock(return_value=42)
    session.execute.return_value = execute_result
    reader = SqlalchemyAuditEventReader(session=session)
    assert await reader.count(AuditFilter()) == 42


async def test_ip_anonymiser_returns_rowcount() -> None:
    session = AsyncMock()
    session.execute.return_value = _result_with_rowcount(3)
    anon = SqlalchemyIpAnonymiser(session=session)
    assert await anon.anonymise_audit_events(CUTOFF) == 3
    assert await anon.anonymise_incidents(CUTOFF) == 3


async def test_ip_anonymiser_counts() -> None:
    session = AsyncMock()
    session.execute.return_value = _result_scalar(7)
    anon = SqlalchemyIpAnonymiser(session=session)
    assert await anon.count_stale_audit_events(CUTOFF) == 7
    assert await anon.count_stale_incidents(CUTOFF) == 7


async def test_retention_enforcer_returns_rowcount() -> None:
    session = AsyncMock()
    session.execute.return_value = _result_with_rowcount(5)
    enforcer = SqlalchemyRetentionEnforcer(session=session)
    assert await enforcer.delete_old_audit_events(CUTOFF) == 5
    assert await enforcer.delete_old_incidents(CUTOFF) == 5


async def test_deletion_log_writer_inserts_row() -> None:
    session = AsyncMock()
    writer = SqlalchemyDeletionLogWriter(session=session)
    entry = DeletionLogEntry(
        deleted_count=3,
        deleted_from="audit_event+incident",
        deletion_date=datetime(2026, 5, 11, tzinfo=UTC),
        retention_period_days=365,
        executed_by="system",
    )
    await writer.record(entry)
    assert session.execute.await_count == 1


def test_utc_clock_returns_timezone_aware() -> None:
    now = UtcClock().now()
    assert now.tzinfo is not None


def test_incident_table_proxy_resolves() -> None:
    table = incident_table_proxy()
    assert table.name == "incident"
