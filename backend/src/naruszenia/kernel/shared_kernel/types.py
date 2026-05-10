"""Opaque identifier types and value objects shared across slices.

NewType wrappers prevent accidental mixing of e.g. ``IncidentId`` and ``UserId``
at type-check time without runtime overhead.
"""

from __future__ import annotations

from datetime import datetime
from typing import NewType
from uuid import UUID

IncidentId = NewType("IncidentId", UUID)
"""Internal UUID — never exposed in the public form response."""

PublicId = NewType("PublicId", str)
"""Human-friendly id like ``AHE-2026-001`` returned to anonymous reporters."""

UserId = NewType("UserId", UUID)
"""Admin user identifier."""

AttachmentId = NewType("AttachmentId", UUID)

Email = NewType("Email", str)
"""Validated at the boundary (Pydantic ``EmailStr``)."""

Timestamp = NewType("Timestamp", datetime)
"""Always timezone-aware (UTC). Domain code asserts this."""
