"""Pure mapping from :class:`IncidentSnapshot` to :class:`UodoDraftSections`.

PRD-015 fixes the section order and the five Polish section labels —
this module owns both. The mapping is a pure function (no I/O); the
template renders the result verbatim without further transformation.

Empty / ``None`` values render as the literal ``"—"`` (em-dash) so the
PDF reader sees an explicit placeholder rather than an empty cell.
Multi-valued enums join with ``", "`` for readability.
"""

from __future__ import annotations

from naruszenia.slices.export.domain.value_objects import (
    IncidentSnapshot,
    UodoDraftSections,
)

__all__ = ["build_sections"]


_EMPTY_PLACEHOLDER = "—"
_MULTI_VALUE_SEPARATOR = ", "


def _opt(value: str | None) -> str:
    """Return ``value`` or the em-dash placeholder when ``value`` is blank."""
    if value is None or value == "":
        return _EMPTY_PLACEHOLDER
    return value


def _opt_int(value: int | None) -> str:
    """Return the integer as string, or em-dash when ``None``."""
    return _EMPTY_PLACEHOLDER if value is None else str(value)


def _opt_bool(value: bool) -> str:
    """Return ``"Tak"`` / ``"Nie"`` (Polish yes/no) — UODO form vocabulary."""
    return "Tak" if value else "Nie"


def _opt_multi(values: tuple[str, ...]) -> str:
    """Join multi-valued enums with ``", "`` or render em-dash when empty."""
    if not values:
        return _EMPTY_PLACEHOLDER
    return _MULTI_VALUE_SEPARATOR.join(values)


def _opt_timestamp(value: object) -> str:
    """Render a UTC ``Timestamp`` as ISO-8601 or em-dash when ``None``."""
    if value is None:
        return _EMPTY_PLACEHOLDER
    iso = value.isoformat()  # type: ignore[attr-defined]
    return str(iso)


def build_sections(
    snapshot: IncidentSnapshot,
    *,
    controller_name: str,
) -> UodoDraftSections:
    """Project one :class:`IncidentSnapshot` to the five UODO ZSI sections.

    Pure function: identical inputs produce identical outputs. The
    template downstream renders the returned object verbatim.

    Args:
        snapshot: The flat read-projection materialised by the wiring
            adapter.
        controller_name: Display name of the data controller — sourced
            from kernel ``Settings`` via the composition root and threaded
            in by :func:`make_export_uodo_draft_pdf`.

    Returns:
        A :class:`UodoDraftSections` instance with the five sections
        populated in PRD-015 order.
    """
    dane_administratora: tuple[tuple[str, str], ...] = (
        ("Administrator danych", _opt(controller_name)),
        ("Identyfikator zgłoszenia", _opt(snapshot.public_id)),
    )

    charakter_naruszenia: tuple[tuple[str, str], ...] = (
        ("Data zgłoszenia", _opt_timestamp(snapshot.report_date)),
        ("Data wystąpienia naruszenia", _opt_timestamp(snapshot.incident_occurred_date)),
        ("Data wykrycia naruszenia", _opt_timestamp(snapshot.discovery_date)),
        ("Rodzaj naruszenia", _opt_multi(snapshot.breach_type)),
        ("Przyczyna naruszenia", _opt(snapshot.breach_cause)),
        ("Szczegóły przyczyny", _opt(snapshot.breach_cause_detail)),
        ("Opis naruszenia", _opt(snapshot.description)),
    )

    kategorie_danych: tuple[tuple[str, str], ...] = (
        ("Szacowana liczba osób, których dane dotyczą", _opt_int(snapshot.affected_persons_count)),
        ("Kategorie osób, których dane dotyczą", _opt_multi(snapshot.person_categories)),
        ("Kategorie danych osobowych", _opt_multi(snapshot.data_categories)),
        ("Dane szczególnych kategorii (art. 9 RODO)", _opt_bool(snapshot.special_categories)),
    )

    ocena_ryzyka: tuple[tuple[str, str], ...] = (
        ("Poziom ryzyka", _opt(snapshot.risk_level)),
        ("Uzasadnienie oceny ryzyka", _opt(snapshot.risk_justification)),
        ("Możliwe konsekwencje naruszenia", _opt_multi(snapshot.potential_consequences)),
    )

    dzialania_naprawcze: tuple[tuple[str, str], ...] = (
        ("Podjęte działania zaradcze", _opt(snapshot.remedial_actions_taken)),
        ("Planowane działania zaradcze", _opt(snapshot.remedial_actions_planned)),
        (
            "Powiadomienie organu nadzorczego (UODO)",
            _opt_bool(snapshot.supervisory_authority_notified),
        ),
        ("Powiadomienie osób, których dane dotyczą", _opt_bool(snapshot.data_subjects_notified)),
    )

    return UodoDraftSections(
        dane_administratora=dane_administratora,
        charakter_naruszenia=charakter_naruszenia,
        kategorie_danych=kategorie_danych,
        ocena_ryzyka=ocena_ryzyka,
        dzialania_naprawcze=dzialania_naprawcze,
    )
