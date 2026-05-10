"""Admin-review slice: DPO-facing list/detail/PATCH endpoints + audit timeline.

Hexagonal layout: ``domain/`` (pure value objects + entities), ``application/``
(ports as ``typing.Protocol`` + use cases), ``adapters/`` (FastAPI driving
router + SQLAlchemy driven repositories). Slice declares its own narrow ports
— it does NOT import from ``incident_intake`` or ``auth``. Composition root
wires the adapters to shared SQLAlchemy tables.
"""
