"""Audit-log slice: read access + lifecycle enforcement for the audit register.

Owns:

- ``GET /api/audit-events`` (paginated, filtered) and ``GET /api/audit-events.csv``
- ``anonymise_old_ips`` scheduled job (RODO Art. 5 / PRD-016 / PRD-035 NULL strategy)
- ``enforce_retention`` scheduled job (RODO Art. 5(1)(e) / PRD-025)

Does NOT own the write path for audit events — the kernel ``AuditLog`` port
remains the canonical writer, used by producing slices.
"""
