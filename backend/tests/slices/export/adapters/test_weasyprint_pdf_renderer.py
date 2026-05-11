"""Integration test for :class:`WeasyprintPdfRenderer`.

Marked ``@pytest.mark.integration`` because it requires the system
libraries WeasyPrint links against (``pango``, ``cairo``, ``libffi``).
The test skips gracefully when those libraries are absent so the
suite stays green on hosts without them; CI installs them via the
Debian apt packages listed in ``docs/architecture.md``.
"""

from __future__ import annotations

import pytest

from tests.slices.export.conftest import FrozenClock, make_snapshot

try:
    from naruszenia.slices.export.adapters.driven.weasyprint_pdf_renderer import (
        WeasyprintPdfRenderer,
        make_template_environment,
    )

    _WEASYPRINT_IMPORT_OK = True
except OSError as exc:
    # WeasyPrint raises OSError when libpango / libcairo cannot be loaded.
    _WEASYPRINT_IMPORT_OK = False
    _WEASYPRINT_IMPORT_ERROR = str(exc)
else:
    _WEASYPRINT_IMPORT_ERROR = ""


pytestmark = pytest.mark.integration


@pytest.fixture
def renderer() -> WeasyprintPdfRenderer:
    if not _WEASYPRINT_IMPORT_OK:
        pytest.skip(f"WeasyPrint system libraries unavailable: {_WEASYPRINT_IMPORT_ERROR}")
    return WeasyprintPdfRenderer(template_env=make_template_environment())


@pytest.mark.asyncio
async def test_renders_non_empty_pdf_bytes(renderer: WeasyprintPdfRenderer) -> None:
    from naruszenia.slices.export.domain.uodo_projection import build_sections
    from naruszenia.slices.export.domain.value_objects import UodoDraftDocument

    snapshot = make_snapshot(public_id="AHE-2026-042")
    sections = build_sections(snapshot, controller_name="AHE Łódź")
    document = UodoDraftDocument(
        public_id="AHE-2026-042",
        app_name="Naruszeń",
        controller_name="AHE Łódź",
        generated_at=FrozenClock().now(),
        sections=sections,
    )

    pdf_bytes = await renderer.render(document)

    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 0
    # Magic header identifies a valid PDF stream.
    assert pdf_bytes.startswith(b"%PDF")


@pytest.mark.asyncio
async def test_render_is_dispatched_to_thread_and_does_not_block(
    renderer: WeasyprintPdfRenderer,
) -> None:
    """Smoke: two concurrent renders both return PDFs.

    The renderer uses ``asyncio.to_thread`` to offload the blocking
    WeasyPrint call; this test confirms back-to-back renders succeed.
    """
    import asyncio

    from naruszenia.slices.export.domain.uodo_projection import build_sections
    from naruszenia.slices.export.domain.value_objects import UodoDraftDocument

    snapshot = make_snapshot(public_id="AHE-2026-001")
    sections = build_sections(snapshot, controller_name="AHE Łódź")
    document = UodoDraftDocument(
        public_id="AHE-2026-001",
        app_name="Naruszeń",
        controller_name="AHE Łódź",
        generated_at=FrozenClock().now(),
        sections=sections,
    )

    pdfs = await asyncio.gather(renderer.render(document), renderer.render(document))
    for pdf in pdfs:
        assert pdf.startswith(b"%PDF")
