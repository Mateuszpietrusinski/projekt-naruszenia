"""Domain events emitted by the incident_intake slice."""

from __future__ import annotations

from dataclasses import dataclass

from naruszenia.kernel.shared_kernel.events import DomainEvent
from naruszenia.kernel.shared_kernel.types import IncidentId, PublicId, Timestamp

__all__ = ["IncidentSubmitted"]


@dataclass(frozen=True)
class IncidentSubmitted(DomainEvent):
    """Published when a new breach report is successfully persisted.

    Subscribers (wired in ``composition.py``):
      * ``slice-audit-log`` — writes an immutable ``INCIDENT_CREATED`` row.
      * Future: ``slice-notifications`` — sends the email confirmation.
    """

    incident_id: IncidentId
    public_id: PublicId
    submitted_at: Timestamp
    reporter_anonymous: bool
