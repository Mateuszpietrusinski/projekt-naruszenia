"""Vertical slices — one folder per user-facing capability.

Slices may NOT import each other. Cross-slice communication goes through the
kernel ``EventBus`` or the composition root's orchestration.

Enforced by ``import-linter`` contracts in ``pyproject.toml``.
"""
