"""Placeholder acceptance tests for planned-but-not-yet-implemented PRDs.

Covers: PRD-006, PRD-024, PRD-025.

This module pins traceability tags for PRDs that exist in docs/prd.md but
do not yet have a backend implementation, OR are structurally frontend-only.
Each test is `@pytest.mark.skip` with a reason explaining what the test
should assert once the feature lands.

- PRD-006 — email confirmation to identified reporters at submission.
  Slice will live at backend/src/naruszenia/slices/email_notifications/
  (planned). When implemented, replace the skip with a real BDD-driven
  acceptance test under backend/tests/bdd/features/email_notifications.feature.

- PRD-024 — WCAG 2.1 AA on the public form. Structurally frontend-only;
  end-to-end coverage lives at frontend/src/features/incident-form/__tests__/
  incident-form.feature (scenarios tagged @PRD-024 @frontend). This stub
  exists so the backend-oriented PRD-traceability script does not flag
  PRD-024 as an orphan.

- PRD-025 — incident data retention policy (purge after configurable
  retention window). Will be implemented as a scheduled job in the
  audit_log slice (planned). When implemented, replace the skip with a
  real acceptance test that fast-forwards the retention clock.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.acceptance


class TestPlannedFeatures:
    """Traceability placeholders for not-yet-implemented PRDs."""

    @pytest.mark.skip(
        reason="PRD-006 (email confirmation) slice not yet implemented; "
        "planned under slices/email_notifications/"
    )
    def test_identified_reporter_receives_email_confirmation(self) -> None:
        """Identified-mode submission triggers a confirmation email with public_id."""

    @pytest.mark.skip(
        reason="PRD-024 (WCAG 2.1 AA) is frontend-only; covered by "
        "frontend/src/features/incident-form/__tests__/incident-form.feature"
    )
    def test_wcag_aa_compliance_pinned_to_frontend_bdd(self) -> None:
        """Traceability anchor — frontend BDD scenarios carry the @PRD-024 tag."""

    @pytest.mark.skip(
        reason="PRD-025 (data retention) scheduled job not yet implemented; "
        "planned under slices/audit_log/ retention scheduler"
    )
    def test_incidents_purged_after_retention_window(self) -> None:
        """Scheduled job removes incidents older than the configured retention period."""
