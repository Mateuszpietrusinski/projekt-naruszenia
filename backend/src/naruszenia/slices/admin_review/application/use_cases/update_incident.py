"""``UpdateIncident`` use case — PATCH mutation + audit-event write.

Validates the :class:`AdminNote` invariants (PRD-011 note length, PRD-033
supervisory date), checks optimistic concurrency (chore-quality-pass P1.4)
against the row's ``version`` column, dispatches to the appropriate
mutator method(s), and appends exactly one audit event per mutation. The
audit write happens in the caller's open transaction so an
:class:`AuditLog.append` failure rolls the mutation back atomically.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any, Protocol, cast

from naruszenia.kernel.observability.audit_event import (
    AuditEntry,
    AuditEventType,
    AuditLog,
)
from naruszenia.kernel.shared_kernel.types import IncidentId, UserId
from naruszenia.slices.admin_review.application.ports.driven import (
    AuditEventReader,
    IncidentMutator,
    IncidentReader,
)
from naruszenia.slices.admin_review.application.ports.driving import UpdateIncident
from naruszenia.slices.admin_review.domain.entities import AdminNote, IncidentDetail
from naruszenia.slices.admin_review.domain.exceptions import (
    IncidentNotFound,
    IncidentVersionConflict,
    NoteTextTooLong,
    SupervisoryDateInFuture,
    SupervisoryDateRequired,
)

__all__ = ["make_update_incident"]


_NOTE_TEXT_MAX = 2000


class _ClockProtocol(Protocol):
    """Minimal clock callable returning the current UTC instant."""

    def __call__(self) -> datetime:
        """Return ``datetime.now(tz=UTC)`` or a frozen test instant."""
        ...


def _default_clock() -> datetime:
    """Return the current UTC instant. Injected as the default clock."""
    return datetime.now(tz=UTC)


def _validate_note(note: AdminNote, today: date) -> None:
    """Raise the appropriate domain exception if ``note`` violates invariants."""
    if note.text is not None and len(note.text) > _NOTE_TEXT_MAX:
        raise NoteTextTooLong(f"note text exceeds {_NOTE_TEXT_MAX} chars")
    if note.supervisory_authority_notified is True and note.supervisory_notification_date is None:
        raise SupervisoryDateRequired(
            "supervisory_notification_date is required when supervisory_authority_notified is True"
        )
    if (
        note.supervisory_notification_date is not None
        and note.supervisory_notification_date > today
    ):
        raise SupervisoryDateInFuture(
            f"supervisory_notification_date {note.supervisory_notification_date} is in the future"
        )


def _submitted_state(note: AdminNote) -> dict[str, Any]:
    """Return the slice of ``note`` the client tried to mutate as a plain dict.

    Drives the 409 diff envelope (design.md §D3 / OQ1: only-differs payload).
    Only fields whose value is not ``None`` are included; ``text`` (the
    internal_note) is excluded because notes do not race in the same way and
    have no conflict semantic — they only append.
    """
    state: dict[str, Any] = {}
    if note.status is not None:
        state["status"] = note.status.value
    if note.risk_level is not None:
        state["risk_level"] = note.risk_level.value
    if note.supervisory_authority_notified is not None:
        state["supervisory_authority_notified"] = note.supervisory_authority_notified
        if note.supervisory_notification_date is not None:
            state["supervisory_notification_date"] = note.supervisory_notification_date.isoformat()
    return state


def _current_state_for_diff(
    detail: IncidentDetail,
    note: AdminNote,
) -> dict[str, Any]:
    """Return the server-side current values for the fields the client touched."""
    state: dict[str, Any] = {}
    if note.status is not None:
        state["status"] = detail.status.value
    if note.risk_level is not None:
        state["risk_level"] = detail.risk_level.value
    if note.supervisory_authority_notified is not None:
        state["supervisory_authority_notified"] = detail.supervisory_authority_notified
        if detail.supervisory_notification_date is not None:
            state["supervisory_notification_date"] = (
                detail.supervisory_notification_date.isoformat()
            )
        elif note.supervisory_notification_date is not None:
            state["supervisory_notification_date"] = None
    return state


def make_update_incident(
    reader: IncidentReader,
    mutator: IncidentMutator,
    audit_reader: AuditEventReader,
    audit_log: AuditLog,
    clock: _ClockProtocol = _default_clock,
) -> UpdateIncident:
    """Build the :class:`UpdateIncident` callable.

    The returned callable applies a single combined UPDATE per request,
    conditional on the row's ``version`` matching ``expected_version`` when
    provided. On a successful mutation a single audit event is written and
    the refreshed detail is returned. On a version mismatch
    :class:`IncidentVersionConflict` is raised with a diff envelope.
    """

    async def update_incident(
        public_id: str,
        note: object,
        actor: object,
        actor_ip: str | None,
        expected_version: int | None = None,
    ) -> IncidentDetail:
        """Validate, apply (version-checked) PATCH, audit, and return detail."""
        admin_note = cast(AdminNote, note)
        admin_id = actor  # AdminId; typed as object in the Protocol

        now = clock()
        _validate_note(admin_note, today=now.date())

        existing = await reader.get_by_public_id(public_id)
        if existing is None:
            raise IncidentNotFound(public_id)

        # Optimistic-concurrency check (chore-quality-pass P1.4 / design §D3).
        # When ``expected_version`` is provided AND already differs from the
        # in-memory snapshot, raise immediately without consuming an UPDATE.
        if (
            expected_version is not None
            and expected_version != existing.version
            and _has_concurrency_relevant_fields(admin_note)
        ):
            raise IncidentVersionConflict(
                current_version=existing.version,
                current_state=_current_state_for_diff(existing, admin_note),
                submitted_state=_submitted_state(admin_note),
            )

        changes: dict[str, object] = {}
        status_changed = admin_note.status is not None and admin_note.status is not existing.status
        risk_changed = (
            admin_note.risk_level is not None and admin_note.risk_level is not existing.risk_level
        )
        supervisory_changed = admin_note.supervisory_authority_notified is not None

        if _has_concurrency_relevant_fields(admin_note) and (
            status_changed or risk_changed or supervisory_changed
        ):
            target_version = expected_version if expected_version is not None else existing.version
            rowcount = await mutator.apply_patch_with_version_check(
                existing.report_id,
                target_version,
                status=admin_note.status if status_changed else None,
                risk_level=admin_note.risk_level if risk_changed else None,
                supervisory_authority_notified=admin_note.supervisory_authority_notified,
                supervisory_notification_date=admin_note.supervisory_notification_date,
            )
            if rowcount == 0:
                # Re-read the row so the conflict payload reflects today's truth.
                fresh = await reader.get_by_public_id(public_id)
                if fresh is None:  # pragma: no cover — defensive
                    raise IncidentNotFound(public_id)
                raise IncidentVersionConflict(
                    current_version=fresh.version,
                    current_state=_current_state_for_diff(fresh, admin_note),
                    submitted_state=_submitted_state(admin_note),
                )
            if status_changed:
                changes["old_status"] = existing.status.value
                assert admin_note.status is not None  # narrowed above
                changes["new_status"] = admin_note.status.value
            if risk_changed:
                changes["old_risk_level"] = existing.risk_level.value
                assert admin_note.risk_level is not None
                changes["new_risk_level"] = admin_note.risk_level.value
            if supervisory_changed:
                changes["supervisory_authority_notified"] = (
                    admin_note.supervisory_authority_notified
                )
                if admin_note.supervisory_notification_date is not None:
                    changes["supervisory_notification_date"] = (
                        admin_note.supervisory_notification_date.isoformat()
                    )

        if admin_note.text is not None:
            changes["note"] = admin_note.text

        event_type = _choose_event_type(admin_note)
        actor_uuid = getattr(admin_id, "value", None)

        await audit_log.append(
            AuditEntry(
                event_type=event_type,
                incident_id=cast(IncidentId, existing.report_id),
                actor_id=cast("UserId | None", actor_uuid),
                actor_ip=actor_ip,
                payload=changes or None,
            )
        )

        refreshed = await reader.get_by_public_id(public_id)
        if refreshed is None:  # pragma: no cover — defensive after mutation
            raise IncidentNotFound(public_id)
        timeline = await audit_reader.list_for_incident(refreshed.report_id)
        notes = [
            str(event.payload.get("note", ""))
            for event in timeline
            if event.event_type == "NOTE_ADDED"
        ]
        from dataclasses import replace

        return replace(refreshed, audit_timeline=timeline, notes=notes)

    return update_incident


def _has_concurrency_relevant_fields(note: AdminNote) -> bool:
    """Return True iff ``note`` carries any field that participates in the version race.

    ``text`` (internal note) is excluded because notes only append and have no
    "stale write" semantics: two admins writing two notes both succeed and the
    audit trail captures both.
    """
    return (
        note.status is not None
        or note.risk_level is not None
        or note.supervisory_authority_notified is not None
    )


def _choose_event_type(note: AdminNote) -> AuditEventType:
    """Pick the most-specific audit event type for the given PATCH payload."""
    only_note = (
        note.text is not None
        and note.status is None
        and note.risk_level is None
        and note.supervisory_authority_notified is None
    )
    if only_note:
        return AuditEventType.NOTE_ADDED
    only_status = (
        note.status is not None
        and note.text is None
        and note.risk_level is None
        and note.supervisory_authority_notified is None
    )
    if only_status:
        return AuditEventType.STATUS_CHANGED
    return AuditEventType.INCIDENT_UPDATED
