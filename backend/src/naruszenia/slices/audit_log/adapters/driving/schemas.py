"""Pydantic schemas for ``GET /api/audit-events`` request and response.

Mass-assignment guarded (``extra="forbid"``) so unknown query parameters
yield a 422, never a silently-ignored field.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

__all__ = [
    "AuditEventItemResponse",
    "AuditEventListResponse",
    "AuditQueryParams",
]


class AuditQueryParams(BaseModel):
    """Validated query parameters for the audit-log listing endpoints."""

    model_config = ConfigDict(extra="forbid")

    event_type: str | None = None
    incident_id: UUID | None = None
    actor_id: UUID | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)


class AuditEventItemResponse(BaseModel):
    """One row in the audit-event list response."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    event_type: str
    actor_id: UUID | None
    actor_ip: str | None
    incident_id: UUID | None
    payload: dict[str, Any] | None
    occurred_at: datetime


class AuditEventListResponse(BaseModel):
    """Top-level paginated response for ``GET /api/audit-events``."""

    model_config = ConfigDict(extra="forbid")

    items: list[AuditEventItemResponse]
    total: int
    limit: int
    offset: int
