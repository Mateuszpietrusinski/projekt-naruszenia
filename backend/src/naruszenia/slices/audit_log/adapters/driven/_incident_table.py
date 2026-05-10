"""Indirect access to the ``incident`` SQLAlchemy ``Table`` object.

The audit-log slice queries the ``incident`` table during anonymisation
and retention. It cannot import from ``naruszenia.slices.incident_intake``
(architectural rule: slices are independent). Instead, the table object is
recovered from the shared kernel ``metadata`` registry — both slices
register their tables there, so the metadata is authoritative.

This module is private (leading underscore) and is only used by adapters.
"""

from __future__ import annotations

from sqlalchemy import Table

from naruszenia.kernel.persistence.base_metadata import metadata

__all__ = ["incident_table_proxy"]


def incident_table_proxy() -> Table:
    """Return the ``incident`` table from the shared ``metadata`` registry.

    Importing intake's ``incident_table`` directly would violate the
    import-linter contract "Slices may not import each other". This indirection
    via ``metadata.tables['incident']`` reaches the same SQLAlchemy object
    without crossing a slice boundary at module-import time.

    Note: the slice that owns the ``incident`` table (``incident_intake``)
    must be imported somewhere in the running process so its table is
    registered with ``metadata``. The composition root guarantees that.
    """
    table = metadata.tables.get("incident")
    if table is None:
        raise RuntimeError(
            "'incident' table is not registered with the shared metadata; "
            "ensure the composition root imports incident_intake before "
            "invoking audit_log adapters.",
        )
    return table
