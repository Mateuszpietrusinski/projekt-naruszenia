"""Kernel: shared infrastructure that all slices may import.

The kernel must NOT import from ``naruszenia.slices`` or ``naruszenia.app``.
Enforced by ``import-linter`` contracts in ``pyproject.toml``.
"""
