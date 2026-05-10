"""Domain exceptions for the admin-review slice.

The driving HTTP adapter maps these onto specific HTTP status codes:
``IncidentNotFound`` → 404, ``InvalidStatusTransition`` → 422,
``NoteTextTooLong`` → 422, ``SupervisoryDateRequired`` → 422,
``SupervisoryDateInFuture`` → 422.
"""

from __future__ import annotations

__all__ = [
    "IncidentNotFound",
    "InvalidStatusTransition",
    "NoteTextTooLong",
    "SupervisoryDateInFuture",
    "SupervisoryDateRequired",
]


class IncidentNotFound(Exception):
    """Raised when an incident with the given ``public_id`` does not exist."""


class InvalidStatusTransition(Exception):
    """Raised when the requested status is not a valid transition from current.

    Reserved for a future change that tightens the transition graph. Currently
    any-to-any transitions are accepted by the use case; this exception is
    kept in the surface so adding rules later is non-breaking.
    """


class NoteTextTooLong(Exception):
    """Raised when an internal note exceeds 2000 characters (PRD-011)."""


class SupervisoryDateRequired(Exception):
    """Raised when ``supervisory_authority_notified=TRUE`` is set without a date.

    See PRD-033: escalation to UODO MUST be accompanied by a known notification
    date so the audit trail records when the controller fulfilled Art. 33.
    """


class SupervisoryDateInFuture(Exception):
    """Raised when ``supervisory_notification_date`` is later than today.

    A future date is meaningless for an event that has already occurred and
    likely indicates a typo in the admin's input.
    """
