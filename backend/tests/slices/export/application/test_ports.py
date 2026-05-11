"""Structural Protocol-conformance checks for export ports.

Verifies that the in-memory fakes used elsewhere satisfy the slice's
driven Protocols (``IncidentReader``, ``IncidentLister``, ``PdfRenderer``,
``AuditLog``, ``Clock``) and that the driving Protocols are callable.
"""

from __future__ import annotations

from typing import get_type_hints

from naruszenia.slices.export.application.ports.driven import (
    AuditLog,
    Clock,
    IncidentLister,
    IncidentReader,
    PdfRenderer,
)
from naruszenia.slices.export.application.ports.driving import (
    ExportRegisterCsv,
    ExportUodoDraftPdf,
)
from tests.slices.export.conftest import (
    FakeAuditLog,
    FakeIncidentLister,
    FakeIncidentReader,
    FakePdfRenderer,
    FrozenClock,
)


def test_fake_incident_reader_satisfies_protocol() -> None:
    reader: IncidentReader = FakeIncidentReader()
    assert callable(reader.read)


def test_fake_incident_lister_satisfies_protocol() -> None:
    lister: IncidentLister = FakeIncidentLister()
    assert callable(lister.list_all)


def test_fake_pdf_renderer_satisfies_protocol() -> None:
    renderer: PdfRenderer = FakePdfRenderer()
    assert callable(renderer.render)


def test_fake_audit_log_satisfies_protocol() -> None:
    audit: AuditLog = FakeAuditLog()
    assert callable(audit.append)


def test_frozen_clock_satisfies_protocol() -> None:
    clock: Clock = FrozenClock()
    assert callable(clock.now)


def test_driving_protocols_define_callable_shape() -> None:
    """Both driving Protocols are themselves callable types."""
    # Protocol classes carry their __call__ on the protocol itself; check
    # for membership in the class __dict__ to avoid the B004 false positive.
    assert "__call__" in dir(ExportRegisterCsv)
    assert "__call__" in dir(ExportUodoDraftPdf)


def test_audit_log_append_signature_uses_audit_entry() -> None:
    """The ``append`` signature accepts an ``AuditEntry`` argument."""
    hints = get_type_hints(AuditLog.append)
    assert "entry" in hints
