"""Domain exceptions raised by audit-log use cases."""

from __future__ import annotations

__all__ = ["AuditFilterValidationError"]


class AuditFilterValidationError(Exception):
    """Raised when an ``AuditFilter`` contains inconsistent parameters.

    Examples that trigger this: ``date_from`` later than ``date_to``,
    ``limit`` negative. The HTTP adapter maps this to HTTP 422.
    """
