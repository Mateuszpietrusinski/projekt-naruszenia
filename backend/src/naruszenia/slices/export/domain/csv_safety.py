r"""CSV-injection escape helper for the register dump.

Per OWASP "CSV Injection" guidance, any cell whose first character is one
of the formula-prefix characters (``=``, ``+``, ``-``, ``@``, ``\t``,
``\r``) can be interpreted as a formula by Microsoft Excel, LibreOffice
Calc, or Google Sheets when the user opens the downloaded file. The
mitigation is to prefix such cells with a single apostrophe (``'``) so
the spreadsheet renders them as plain text.

The escape is applied uniformly to every cell handed to ``csv.writer`` in
the CSV projection — a column allowlist is intentionally avoided because
future schema additions can introduce new free-text columns and an
allowlist is easy to forget. The cost is a cosmetic apostrophe on the
rare safe cell that happens to start with one of these characters (e.g.
a future numeric column with negative values); per design.md D8 this
trade-off is accepted.

Pure function: no I/O, no clock reads, no third-party imports.
"""

from __future__ import annotations

__all__ = ["FORMULA_PREFIX_CHARS", "escape_csv_cell"]


FORMULA_PREFIX_CHARS: frozenset[str] = frozenset({"=", "+", "-", "@", "\t", "\r"})
"""Characters that, when first in a cell, can trigger formula evaluation."""


def escape_csv_cell(value: str) -> str:
    r"""Return ``value`` prefixed with ``'`` iff it starts with a formula char.

    Empty strings and strings whose first character is NOT in
    :data:`FORMULA_PREFIX_CHARS` are returned unchanged. The check is
    purely on the first character — a value like ``"foo=bar"`` is
    untouched because the leading character is safe.

    Args:
        value: The cell value to inspect.

    Returns:
        The original value, or ``"'" + value`` if the first character is
        one of ``=``, ``+``, ``-``, ``@``, ``\t``, ``\r``.
    """
    if not value:
        return value
    if value[0] in FORMULA_PREFIX_CHARS:
        return "'" + value
    return value
