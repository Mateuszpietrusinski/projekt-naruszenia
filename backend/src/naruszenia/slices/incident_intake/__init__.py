"""Incident intake slice: public breach-report submission endpoint.

Implements GDPR Art. 33 ust. 3 lit. a-d for the unauthenticated public form.
Form sections A-H and J from ``docs/research/schema-formularza.md §1`` are
covered; section I (attachments) is a separate slice.

This slice MUST NOT import from any other slice or from ``naruszenia.app``.
"""
