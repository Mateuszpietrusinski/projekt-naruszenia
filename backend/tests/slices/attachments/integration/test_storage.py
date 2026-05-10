"""Filesystem + MIME integration tests.

Marked ``@pytest.mark.integration`` because they touch the real
filesystem and optionally the ``libmagic`` library. The MIME test
gracefully degrades to the prefix-based fallback when libmagic is
absent so the suite stays green on hosts without it.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from naruszenia.slices.attachments.adapters.driven.local_file_storage import (
    LocalFileStorage,
)
from naruszenia.slices.attachments.adapters.driven.magic_mime_validator import (
    MagicMimeValidator,
    PrefixMimeValidator,
)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_local_storage_roundtrip(tmp_path: Path) -> None:
    storage = LocalFileStorage(base_dir=tmp_path)
    await storage.write("incident-x/abc.pdf", b"\x00\x01\x02hello")
    assert (tmp_path / "incident-x" / "abc.pdf").exists()
    assert await storage.read("incident-x/abc.pdf") == b"\x00\x01\x02hello"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_local_storage_rejects_escape(tmp_path: Path) -> None:
    storage = LocalFileStorage(base_dir=tmp_path)
    with pytest.raises(ValueError):
        await storage.write("/etc/passwd", b"nope")
    with pytest.raises(ValueError):
        await storage.write("../escape.bin", b"nope")


@pytest.mark.integration
def test_prefix_mime_detects_pdf_and_png() -> None:
    detector = PrefixMimeValidator()
    assert detector.detect(b"%PDF-1.4 fake") == "application/pdf"
    assert detector.detect(b"\x89PNG\r\n\x1a\n...") == "image/png"
    assert detector.detect(b"\x7fELF\x02") == "application/x-executable"


@pytest.mark.integration
def test_magic_mime_falls_back_when_libmagic_absent() -> None:
    # MagicMimeValidator catches ImportError/OSError internally; either
    # path returns a meaningful MIME string for the PDF magic sequence.
    detector = MagicMimeValidator()
    assert detector.detect(b"%PDF-1.4 fake") == "application/pdf"
