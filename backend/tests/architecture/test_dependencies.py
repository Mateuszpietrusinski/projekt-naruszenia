"""Architectural dependency rules.

These tests duplicate the contracts in ``pyproject.toml`` so they run as part
of ``pytest -m architecture`` (not just ``lint-imports``). Both must pass on
every CI run.

Rules enforced:
1. Slices may not import each other.
2. Slices may not import ``naruszenia.app``.
3. The kernel may not import ``naruszenia.app`` or any slice.
4. Domain layer is pure (no FastAPI / SQLAlchemy / httpx / pydantic-settings).
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC_ROOT = Path(__file__).resolve().parents[2] / "src" / "naruszenia"


def _iter_python_files(root: Path) -> list[Path]:
    return [p for p in root.rglob("*.py") if "__pycache__" not in p.parts]


def _imports_of(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    out: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            out.append(node.module)
    return out


def _module_for(path: Path) -> str:
    rel = path.relative_to(SRC_ROOT.parent)
    return ".".join(rel.with_suffix("").parts)


@pytest.mark.architecture
def test_slices_do_not_import_each_other() -> None:
    """No slice may import another slice's module."""
    slices_root = SRC_ROOT / "slices"
    if not slices_root.exists():
        pytest.skip("no slices yet")

    violations: list[tuple[str, str]] = []
    for path in _iter_python_files(slices_root):
        own_slice = path.relative_to(slices_root).parts[0]
        for imp in _imports_of(path):
            if imp.startswith("naruszenia.slices.") and not imp.startswith(
                f"naruszenia.slices.{own_slice}"
            ):
                violations.append((_module_for(path), imp))

    assert not violations, f"Cross-slice imports detected: {violations}"


@pytest.mark.architecture
def test_slices_do_not_import_app() -> None:
    """A slice must not import the composition root."""
    slices_root = SRC_ROOT / "slices"
    if not slices_root.exists():
        pytest.skip("no slices yet")

    violations: list[tuple[str, str]] = []
    for path in _iter_python_files(slices_root):
        for imp in _imports_of(path):
            if imp.startswith("naruszenia.app"):
                violations.append((_module_for(path), imp))

    assert not violations, f"Slice imports app: {violations}"


@pytest.mark.architecture
def test_kernel_does_not_import_app_or_slices() -> None:
    """The kernel must remain free of upstream dependencies."""
    kernel_root = SRC_ROOT / "kernel"

    violations: list[tuple[str, str]] = []
    for path in _iter_python_files(kernel_root):
        for imp in _imports_of(path):
            if imp.startswith(("naruszenia.app", "naruszenia.slices")):
                violations.append((_module_for(path), imp))

    assert not violations, f"Kernel imports app/slices: {violations}"


@pytest.mark.architecture
def test_domain_layer_is_pure() -> None:
    """Domain modules may not import I/O or web-framework libraries."""
    slices_root = SRC_ROOT / "slices"
    if not slices_root.exists():
        pytest.skip("no slices yet")

    forbidden = ("fastapi", "sqlalchemy", "httpx", "pydantic_settings", "uvicorn")
    violations: list[tuple[str, str]] = []
    for path in _iter_python_files(slices_root):
        if "domain" not in path.relative_to(slices_root).parts:
            continue
        for imp in _imports_of(path):
            top = imp.split(".", 1)[0]
            if top in forbidden:
                violations.append((_module_for(path), imp))

    assert not violations, f"Impure imports in domain layer: {violations}"
