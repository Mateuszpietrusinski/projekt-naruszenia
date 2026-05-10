"""PRD ↔ acceptance-tests traceability check.

Walks ``docs/prd.md`` for ``PRD-\\d+`` and
``backend/tests/acceptance/**/*.py`` for ``Covers: PRD-\\d+`` references.

Fails (exit 1) on:
  * orphan: PRD-### in docs without an acceptance test reference
  * dangling: ``Covers: PRD-###`` in tests without an entry in docs

Run with::

    python scripts/check_prd_traceability.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRD_FILE = ROOT / "docs" / "prd.md"
ACCEPTANCE_DIR = ROOT / "backend" / "tests" / "acceptance"

PRD_PATTERN = re.compile(r"\bPRD-(\d{3,})\b")
COVERS_PATTERN = re.compile(r"Covers:\s*((?:PRD-\d{3,}(?:,\s*)?)+)")


def main() -> int:
    if not PRD_FILE.exists():
        print(f"missing: {PRD_FILE}", file=sys.stderr)
        return 1

    prd_ids = set(PRD_PATTERN.findall(PRD_FILE.read_text(encoding="utf-8")))

    covered: set[str] = set()
    if ACCEPTANCE_DIR.exists():
        for path in ACCEPTANCE_DIR.rglob("test_*.py"):
            text = path.read_text(encoding="utf-8")
            for block in COVERS_PATTERN.findall(text):
                covered.update(PRD_PATTERN.findall(block))

    orphans = sorted(prd_ids - covered)
    dangling = sorted(covered - prd_ids)

    if not orphans and not dangling:
        print(f"PRD traceability OK ({len(prd_ids)} requirements, {len(covered)} covered).")
        return 0

    if orphans:
        print("Orphan requirements (in docs/prd.md, no acceptance test):")
        for o in orphans:
            print(f"  PRD-{o}")
    if dangling:
        print("Dangling references (in tests, not in docs/prd.md):")
        for d in dangling:
            print(f"  PRD-{d}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
