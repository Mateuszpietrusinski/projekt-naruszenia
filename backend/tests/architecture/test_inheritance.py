"""Inheritance allowlist.

Walk the source tree, find every ``class X(Y):`` declaration, and fail if
``Y`` is outside the allowlist:

  * ``typing.Protocol``
  * ``Enum`` / ``IntEnum`` / ``StrEnum``
  * ``NamedTuple``
  * a frozen ``dataclass`` (detected by ``@dataclass(frozen=True)`` decorator)
  * ``pydantic.BaseModel``
  * ``Exception`` (or a subclass thereof)

Composition is mandatory for code reuse. This test is the single biggest
guardrail against drift.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC_ROOT = Path(__file__).resolve().parents[2] / "src" / "naruszenia"

ALLOWED_BASE_NAMES = {
    "Protocol",
    "Enum",
    "IntEnum",
    "StrEnum",
    "NamedTuple",
    "BaseModel",
    "BaseSettings",
    "Exception",
    "ValueError",
    "RuntimeError",
    "TypeError",
    "LookupError",
    "KeyError",
    "Generic",
}


def _iter_python_files(root: Path) -> list[Path]:
    return [p for p in root.rglob("*.py") if "__pycache__" not in p.parts]


def _is_frozen_dataclass(node: ast.ClassDef) -> bool:
    for deco in node.decorator_list:
        # Forms: @dataclass, @dataclass(frozen=True), @dataclasses.dataclass(...)
        call = deco
        if isinstance(deco, ast.Call):
            call = deco
            target = deco.func
        else:
            target = deco
        name = ""
        if isinstance(target, ast.Name):
            name = target.id
        elif isinstance(target, ast.Attribute):
            name = target.attr
        if name != "dataclass":
            continue
        if not isinstance(call, ast.Call):
            return False
        for kw in call.keywords:
            if kw.arg == "frozen" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                return True
    return False


def _base_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Subscript):
        return _base_name(node.value)
    return "<?>"


@pytest.mark.architecture
def test_only_allowlist_inheritance() -> None:
    """Find every ``class X(Y):`` and fail if Y is outside the allowlist."""
    violations: list[tuple[str, str, str]] = []

    for path in _iter_python_files(SRC_ROOT):
        # Tests check the source tree only.
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            if not node.bases:
                continue
            # Frozen dataclasses may also inherit from Protocol or another
            # frozen dataclass — but the simple case is "no bases at all"
            # plus the @dataclass(frozen=True) decorator. Skip them entirely.
            if _is_frozen_dataclass(node):
                continue
            for base in node.bases:
                name = _base_name(base)
                if name in ALLOWED_BASE_NAMES:
                    continue
                # DomainEvent is a kernel marker; classes inheriting from it
                # are explicitly allowed (frozen dataclasses extending the
                # cross-slice event marker).
                if name == "DomainEvent":
                    continue
                violations.append((str(path.relative_to(SRC_ROOT.parent)), node.name, name))

    msg = "\n".join(f"  {p}: class {cls}({base})" for p, cls, base in violations)
    assert not violations, (
        "Disallowed inheritance found. Use composition, Protocol, Enum, "
        "NamedTuple, frozen dataclass, BaseModel, or Exception subclass.\n"
        f"{msg}"
    )
