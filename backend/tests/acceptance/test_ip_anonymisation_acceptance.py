"""Acceptance test for IP anonymisation (PRD-035).

Covers: PRD-035.

Tests that reporter IP addresses are irreversibly anonymised (set to NULL)
72 hours after incident creation via a scheduled job. This slice is not yet
implemented; this file serves as a placeholder for traceability.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.acceptance


class TestIpAnonymisation:
    """IP anonymisation job compliance with PRD-035."""

    @pytest.mark.skip(reason="PRD-035 slice not yet implemented")
    def test_ip_is_stored_at_submission(self) -> None:
        """Reporter IP is stored upon incident creation."""
        pass

    @pytest.mark.skip(reason="PRD-035 slice not yet implemented")
    def test_ip_is_nulled_after_72_hours(self) -> None:
        """IP is set to NULL exactly 72 hours after creation."""
        pass

    @pytest.mark.skip(reason="PRD-035 slice not yet implemented")
    def test_anonymised_ip_in_exports(self) -> None:
        """Anonymised IP (NULL) appears as empty in exports."""
        pass

    @pytest.mark.skip(reason="PRD-035 slice not yet implemented")
    def test_anonymisation_audit_event_logged(self) -> None:
        """Anonymisation is recorded in audit log with type=IP_ANONYMISED."""
        pass
