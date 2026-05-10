"""Auth-slice audit event type aliases.

Maps the human-readable names from the OpenSpec scenarios (``LOGIN_SUCCESS``,
``LOGIN_FAILURE``, ``LOGOUT``) onto the existing kernel
:class:`AuditEventType` values (``ADMIN_LOGIN``, ``ADMIN_LOGIN_FAILED``,
``ADMIN_LOGOUT``). The kernel enum is closed; this slice does not extend it.
The auth slice owns the *naming* — the kernel owns the *string identity*.
"""

from __future__ import annotations

from typing import Final

from naruszenia.kernel.observability.audit_event import AuditEventType

LOGIN_SUCCESS: Final[AuditEventType] = AuditEventType.ADMIN_LOGIN
"""Kernel event written on successful admin login (scenario tag ``LOGIN_SUCCESS``)."""

LOGIN_FAILURE: Final[AuditEventType] = AuditEventType.ADMIN_LOGIN_FAILED
"""Kernel event written on failed admin login (scenario tag ``LOGIN_FAILURE``)."""

LOGOUT: Final[AuditEventType] = AuditEventType.ADMIN_LOGOUT
"""Kernel event written on admin logout (scenario tag ``LOGOUT``)."""
