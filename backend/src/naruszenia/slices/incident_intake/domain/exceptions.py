"""Domain exceptions for incident_intake.

Translated to HTTP 422 by the driving HTTP adapter. All inherit from
``IncidentValidationError`` (an :class:`Exception` subclass — allowed by the
inheritance allowlist).
"""

from __future__ import annotations

__all__ = [
    "AnonymousReporterContactProvided",
    "BreachCauseDetailMissing",
    "DelayJustificationMissing",
    "IdentifiedReporterFieldsMissing",
    "IncidentValidationError",
    "SubjectsNotificationReasonMissing",
]


class IncidentValidationError(Exception):
    """Base exception for cross-field business rule violations.

    Caught by the driving HTTP adapter and converted to ``HTTP 422`` with a
    JSON ``{"detail": str(exc)}`` body so the frontend can surface
    field-level guidance.
    """


class DelayJustificationMissing(IncidentValidationError):
    """Raised when ``report_date - incident_detected_date > 72h`` and no reason given.

    Implements the Art. 33 ust. 1 RODO requirement that late submissions
    must include the reason for delay.
    """


class BreachCauseDetailMissing(IncidentValidationError):
    """Raised when ``breach_cause = OTHER`` but ``breach_cause_detail`` is empty."""


class AnonymousReporterContactProvided(IncidentValidationError):
    """Raised when an anonymous submission carries identifying fields."""


class SubjectsNotificationReasonMissing(IncidentValidationError):
    """Raised when ``subjects_notified=False`` and no justification is given."""


class IdentifiedReporterFieldsMissing(IncidentValidationError):
    """Raised when ``reporter_anonymous=False`` lacks first/last name, email, or role."""
