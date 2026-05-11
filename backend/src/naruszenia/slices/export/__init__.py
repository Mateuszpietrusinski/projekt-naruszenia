"""Admin-only CSV register dump + per-incident UODO ZSI PDF draft.

Covers PRD-014 (internal register as CSV) and PRD-015 (UODO ZSI PDF draft).
Both endpoints are streaming-friendly read paths. They never persist any
export artefact and they write one ``EXPORT_CSV`` / ``EXPORT_PDF`` audit
event each on successful completion.
"""
