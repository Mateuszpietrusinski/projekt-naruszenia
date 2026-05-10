"""Composition root + FastAPI entry point.

The ONLY module that may import from both kernel and every slice. Ports are
wired here; no adapter is imported anywhere else.
"""
