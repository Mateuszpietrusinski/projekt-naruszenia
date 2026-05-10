"""MIME validator that reads magic bytes — ``python-magic`` if available.

Falls back to a hand-rolled signature table for the allowed-MIME set
when libmagic is not installed.

Composition order:

1. The production adapter tries ``python-magic`` first (covers every
   MIME the OS knows about).
2. If libmagic is not installed (some CI / dev hosts on macOS without
   ``brew install libmagic``), the adapter falls back to a deterministic
   prefix-based detector that recognises the slice's allowed MIME set
   plus the executable headers we need to block.

Tests substitute a :class:`FakeMimeValidator` returning a configured
string; this adapter is only exercised in integration tests where the
hosting system has the library installed.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["MagicMimeValidator", "PrefixMimeValidator"]


# Magic-byte signatures we can reliably match without libmagic. Order
# matters — first match wins, so longer / more specific signatures come
# before shorter prefixes.
_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"%PDF-", "application/pdf"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"PK\x03\x04", "application/zip"),  # zip-family (incl. docx/xlsx wrapper)
    (b"\x7fELF", "application/x-executable"),
    (b"MZ", "application/x-msdownload"),
    (b"#!/bin/sh", "application/x-sh"),
    (b"#!/bin/bash", "application/x-sh"),
    (b"#!/usr/bin/env python", "application/x-python"),
    (b"#!python", "application/x-python"),
)


def _prefix_detect(data: bytes) -> str:
    """Detect MIME from leading bytes using the local signature table.

    Returns ``text/plain`` when no signature matches and the buffer is
    plausibly text (all bytes in the ASCII printable + whitespace range),
    otherwise ``application/octet-stream``.
    """
    for prefix, mime in _SIGNATURES:
        if data.startswith(prefix):
            # zip headers can wrap docx/xlsx; the central directory tells
            # them apart, but for the slice's purposes treating the
            # generic ZIP as ``application/zip`` is enough — it is NOT in
            # the allow-list, so the use case rejects it.
            return mime
    sample = data[:512]
    if sample and all(b in _PRINTABLE for b in sample):
        return "text/plain"
    return "application/octet-stream"


_PRINTABLE: frozenset[int] = frozenset(
    [*range(0x20, 0x7F), 0x09, 0x0A, 0x0D]
)


@dataclass(frozen=True)
class PrefixMimeValidator:
    """libmagic-free MIME detector backed by a small signature table.

    Used as the fallback when ``python-magic`` cannot load libmagic, and
    as the default in unit tests so the suite runs on any host.
    """

    def detect(self, data: bytes) -> str:
        """Return the MIME string for ``data``'s leading bytes."""
        return _prefix_detect(data)


@dataclass(frozen=True)
class MagicMimeValidator:
    """Production MIME detector — prefers libmagic, falls back gracefully.

    Composition root constructs one instance per process. The detector
    is stateless; safe to share across requests.
    """

    def detect(self, data: bytes) -> str:
        """Return the MIME string for ``data`` using libmagic if available."""
        try:
            import magic

            return str(magic.from_buffer(data, mime=True))
        except (ImportError, OSError):
            return _prefix_detect(data)
