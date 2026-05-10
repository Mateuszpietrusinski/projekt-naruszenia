"""Acceptance test for attachment soft-hide lifecycle (PRD-036).

Covers: PRD-036.

Tests that admins can hide attachments from view (soft-delete) without
permanently removing them from the database. Hidden attachments are excluded
from the default list but remain available for audit trails and compliance.
This slice is not yet implemented; this file serves as a placeholder for
traceability.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.acceptance


class TestAttachmentLifecycle:
    """Attachment soft-hide compliance with PRD-036."""

    @pytest.mark.skip(reason="PRD-036 slice not yet implemented")
    def test_admin_hides_attachment_from_list(self) -> None:
        """Admin can hide an attachment via PATCH with is_hidden=true."""
        pass

    @pytest.mark.skip(reason="PRD-036 slice not yet implemented")
    def test_hidden_attachments_excluded_from_default_list(self) -> None:
        """GET /attachments returns only is_hidden=false by default."""
        pass

    @pytest.mark.skip(reason="PRD-036 slice not yet implemented")
    def test_admin_can_unhide_attachment(self) -> None:
        """Admin can unhide an attachment via PATCH with is_hidden=false."""
        pass

    @pytest.mark.skip(reason="PRD-036 slice not yet implemented")
    def test_hide_operation_audit_logged(self) -> None:
        """Hiding creates ATTACHMENT_HIDDEN audit event."""
        pass

    @pytest.mark.skip(reason="PRD-036 slice not yet implemented")
    def test_unhide_operation_audit_logged(self) -> None:
        """Unhiding creates ATTACHMENT_UNHIDDEN audit event."""
        pass

    @pytest.mark.skip(reason="PRD-036 slice not yet implemented")
    def test_hidden_attachments_deleted_by_retention_job(self) -> None:
        """Hidden attachments are still deleted after 12 months (PRD-025)."""
        pass
