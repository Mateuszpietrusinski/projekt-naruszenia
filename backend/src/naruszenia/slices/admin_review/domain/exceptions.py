"""Domain exceptions for the admin-review slice.

The driving HTTP adapter maps these onto specific HTTP status codes:
``IncidentNotFound`` → 404, ``InvalidStatusTransition`` → 422,
``NoteTextTooLong`` → 422, ``SupervisoryDateRequired`` → 422,
``SupervisoryDateInFuture`` → 422,
``IncidentVersionConflict`` → 409 (chore-quality-pass P1.4).
"""

from __future__ import annotations

from typing import Any

__all__ = [
    "IncidentNotFound",
    "IncidentVersionConflict",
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


class IncidentVersionConflict(Exception):
    """Raised when the PATCH ``If-Match`` does not match the row's ``version``.

    The HTTP layer maps this onto HTTP 409 with a diff envelope listing only
    the fields the client tried to change (per design.md §D3 / OQ1). The
    payload captures both the current server state and the rejected
    submission so the frontend can render a side-by-side picker.

    Attributes:
        current_version: The row's ``version`` value at the time the
            conflict was detected.
        current_state: Mapping of the field names the client tried to
            mutate to the corresponding server-side values.
        submitted_state: The same field names mapped to the client's
            (now-rejected) submitted values.
    """

    def __init__(
        self,
        current_version: int,
        current_state: dict[str, Any],
        submitted_state: dict[str, Any],
    ) -> None:
        """Capture the conflict's full envelope context for the HTTP layer."""
        super().__init__(
            f"incident version conflict: server={current_version}",
        )
        self.current_version = current_version
        self.current_state = current_state
        self.submitted_state = submitted_state
