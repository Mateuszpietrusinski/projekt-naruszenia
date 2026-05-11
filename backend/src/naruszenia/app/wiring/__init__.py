"""Per-slice wiring helpers called by :mod:`naruszenia.app.main`.

Each ``_wire_<slice>(app, ctx, ...)`` function constructs the slice's
adapters, builds use cases via the slice's ``make_*`` factories, and mounts
the slice's HTTP router on the FastAPI app. Wiring code is the ONLY allowed
import-across-slices site (composition root territory).
"""

# Import order matters: incident_intake owns the canonical ``incident``
# table (no ``extend_existing``); admin_review redeclares it with
# ``extend_existing=True``. Import intake first so its declaration wins.
from naruszenia.app.wiring.intake import wire_intake  # noqa: I001
from naruszenia.app.wiring.admin_review import wire_admin_review
from naruszenia.app.wiring.attachments import wire_attachments
from naruszenia.app.wiring.audit_log import wire_audit_log
from naruszenia.app.wiring.auth import wire_auth
from naruszenia.app.wiring.export import wire_export

__all__ = [
    "wire_admin_review",
    "wire_attachments",
    "wire_audit_log",
    "wire_auth",
    "wire_export",
    "wire_intake",
]
