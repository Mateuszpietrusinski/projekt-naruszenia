"""Clock adapter returning the current UTC datetime.

Injected so tests can substitute a fixed-time fake and exercise the
anonymisation / retention windows deterministically.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

__all__ = ["UtcClock"]


@dataclass(frozen=True)
class UtcClock:
    """Concrete ``Clock`` returning ``datetime.now(UTC)``."""

    def now(self) -> datetime:
        """Return the current UTC datetime."""
        return datetime.now(tz=UTC)
