"""Acceptance tests for the admin-review slice.

Covers: PRD-008, PRD-009, PRD-010, PRD-011, PRD-020, PRD-023, PRD-033, PRD-034.

The admin-review slice exposes GET /api/incidents (list with filters +
pagination), GET /api/incidents/{public_id} (full detail + audit timeline),
PATCH /api/incidents/{public_id} (status / note / risk_level / supervisory
fields with audit fan-out), and GET /api/incidents/{public_id}/audit
(read-only audit timeline).

End-to-end behaviour for these endpoints is exercised by the slice's
pytest-bdd scenarios at backend/tests/bdd/features/admin_review.feature.
This file declares PRD coverage for the PRD-traceability gate and pins
the canonical PRD-### tags to a single backend acceptance module.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.acceptance


class TestAdminReviewAcceptance:
    """Admin-review PRD coverage stub — full E2E lives in pytest-bdd."""

    @pytest.mark.skip(
        reason="PRD-008 / PRD-009 / PRD-010 / PRD-011 covered by "
        "backend/tests/bdd/features/admin_review.feature scenarios"
    )
    def test_admin_review_list_detail_patch_audit_via_bdd(self) -> None:
        """End-to-end scenarios for list, detail, PATCH, and audit timeline."""

    @pytest.mark.skip(reason="PRD-020 (audit log read-only) covered by audit-log slice BDD")
    def test_audit_log_is_read_only(self) -> None:
        """No HTTP verb on audit endpoints mutates audit_event rows."""

    @pytest.mark.skip(reason="PRD-023 (internal breach register) covered by detail-shape BDD")
    def test_detail_response_exposes_register_fields(self) -> None:
        """GET /api/incidents/{public_id} surfaces Art. 33 ust. 5 fields."""

    @pytest.mark.skip(
        reason="PRD-033 (supervisory date) covered by admin-review BDD PATCH scenarios"
    )
    def test_supervisory_notified_true_requires_date(self) -> None:
        """PATCH with supervisory_authority_notified=TRUE requires a date ≤ today."""

    @pytest.mark.skip(
        reason="PRD-034 (DPO contact required) covered by incident-intake validation BDD"
    )
    def test_dpo_contact_required_when_org_has_dpo(self) -> None:
        """Submitting org_has_dpo=TRUE without DPO contact rejects with 422."""
