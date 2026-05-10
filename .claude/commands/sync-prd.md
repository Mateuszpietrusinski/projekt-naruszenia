# /sync-prd

Runs the PRD-traceability check.

## Dispatch

Launch `prd-keeper` with this directive (read-only mode):

> Run `python scripts/check_prd_traceability.py` (once added). Report orphans (PRD-### in docs/prd.md without an acceptance test reference) and dangling references (Covers: PRD-### in tests with no entry in docs/prd.md). If everything matches, report "all linked".
