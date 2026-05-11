"""Unit tests for the CSV-injection escape helper (P1.7 / design.md D8).

Each formula-prefix character listed by OWASP gets its own positive test;
the OWASP example payloads and a handful of safe cell shapes exercise
the pass-through path.
"""

from __future__ import annotations

import pytest

from naruszenia.slices.export.domain.csv_safety import (
    FORMULA_PREFIX_CHARS,
    escape_csv_cell,
)


@pytest.mark.parametrize(
    "leading",
    ["=", "+", "-", "@", "\t", "\r"],
)
def test_each_formula_prefix_character_is_escaped(leading: str) -> None:
    """Every OWASP-listed prefix char triggers the single-quote prefix."""
    raw = f"{leading}cmd|' /c calc'!A1"
    escaped = escape_csv_cell(raw)
    assert escaped == "'" + raw
    assert escaped[0] == "'"
    assert escaped[1] == leading


def test_owasp_excel_dynamic_data_exchange_payload_is_escaped() -> None:
    """The canonical OWASP DDE payload starts with ``=`` and must be escaped."""
    raw = '=cmd|"/c calc"!A1'
    assert escape_csv_cell(raw) == "'" + raw


def test_owasp_hyperlink_payload_is_escaped() -> None:
    """The OWASP HYPERLINK payload starts with ``=`` and must be escaped."""
    raw = '=HYPERLINK("http://malicious.example/x","Click")'
    assert escape_csv_cell(raw) == "'" + raw


def test_owasp_plus_prefix_payload_is_escaped() -> None:
    """A ``+``-prefixed value is treated as a formula by some calc engines."""
    raw = "+SUM(A1:A2)"
    assert escape_csv_cell(raw) == "'+SUM(A1:A2)"


def test_owasp_at_prefix_payload_is_escaped() -> None:
    """The Lotus 1-2-3 style ``@SUM`` payload must be escaped."""
    raw = "@SUM(1+1)*cmd|'/c calc'!A0"
    assert escape_csv_cell(raw) == "'" + raw


def test_safe_text_is_passed_through_unchanged() -> None:
    """Cells whose first char is safe are returned identical."""
    assert escape_csv_cell("ACME Sp. z o.o.") == "ACME Sp. z o.o."


def test_iso_date_string_is_passed_through_unchanged() -> None:
    """ISO-8601 date-time strings start with a digit and are not escaped."""
    assert escape_csv_cell("2026-05-11T10:00:00+00:00") == "2026-05-11T10:00:00+00:00"


def test_empty_string_is_passed_through_unchanged() -> None:
    """The empty string short-circuits the prefix check."""
    assert escape_csv_cell("") == ""


def test_cell_with_internal_formula_char_is_not_escaped() -> None:
    """Only the FIRST character matters — internal ``=`` is harmless."""
    assert escape_csv_cell("foo=bar") == "foo=bar"


def test_anonymous_email_literal_is_passed_through_unchanged() -> None:
    """The ``[anonymous]`` literal starts with ``[`` and stays unchanged."""
    assert escape_csv_cell("[anonymous]") == "[anonymous]"


def test_boolean_strings_are_passed_through_unchanged() -> None:
    """The CSV ``true`` / ``false`` cells are safe."""
    assert escape_csv_cell("true") == "true"
    assert escape_csv_cell("false") == "false"


def test_breach_type_semicolon_join_is_passed_through_unchanged() -> None:
    """Semicolon-joined multi-value cells start with a letter — safe."""
    assert escape_csv_cell("CONFIDENTIALITY;INTEGRITY") == "CONFIDENTIALITY;INTEGRITY"


def test_minus_prefix_negative_number_is_escaped() -> None:
    """Trade-off documented in design.md §D8: negative numbers ARE escaped."""
    raw = "-12345"
    assert escape_csv_cell(raw) == "'-12345"


def test_module_export_lists_helper() -> None:
    """The helper is reachable via the module's public surface."""
    from naruszenia.slices.export.domain import csv_safety

    assert "escape_csv_cell" in csv_safety.__all__
    assert "FORMULA_PREFIX_CHARS" in csv_safety.__all__


def test_formula_prefix_chars_matches_owasp_list() -> None:
    """The exported set is exactly the six chars listed by OWASP CSV-Injection."""
    expected = frozenset({"=", "+", "-", "@", "\t", "\r"})
    assert expected == FORMULA_PREFIX_CHARS
