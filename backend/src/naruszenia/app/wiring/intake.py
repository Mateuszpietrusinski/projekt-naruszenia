"""Wire the incident-intake slice into the FastAPI app.

The intake repository takes the ``async_sessionmaker`` directly (it opens
its own session per call), so this wiring is a simple one-shot construction
of the use case + router.
"""

from __future__ import annotations

from fastapi import FastAPI

from naruszenia.app.composition import AppContext
from naruszenia.app.wiring._shared import EventBusPublisher, UtcClock
from naruszenia.slices.incident_intake.adapters.driven.sqlalchemy_incident_repository import (
    SqlAlchemyIncidentRepository,
)
from naruszenia.slices.incident_intake.adapters.driving.http import (
    IntakeConfig,
    make_incident_router,
)
from naruszenia.slices.incident_intake.application.use_cases.submit_incident import (
    make_submit_incident,
)

__all__ = ["wire_intake"]


def wire_intake(app: FastAPI, ctx: AppContext) -> None:
    """Mount the incident-intake router on ``app``.

    Builds the SQLAlchemy repository against the shared sessionmaker, an
    event-bus-backed publisher, and the UTC clock; constructs the
    ``SubmitIncident`` use case; mounts the router with the per-deployment
    rate-limit policy.
    """
    repo = SqlAlchemyIncidentRepository(sessionmaker=ctx.session_factory)
    publisher = EventBusPublisher(bus=ctx.event_bus)
    clock = UtcClock()
    use_case = make_submit_incident(repo=repo, events=publisher, clock=clock)
    router = make_incident_router(
        use_case=use_case,
        config=IntakeConfig(rate_limit_per_minute=ctx.settings.intake_rate_limit_per_minute),
        limiter=ctx.rate_limiter,
    )
    app.include_router(router)
