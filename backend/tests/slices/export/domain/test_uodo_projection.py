"""Unit tests for :func:`build_sections` (PRD-015 layout mapping)."""

from __future__ import annotations

from naruszenia.slices.export.domain.uodo_projection import build_sections
from tests.slices.export.conftest import make_snapshot

_CONTROLLER = "Akademia Humanistyczno-Ekonomiczna w Łodzi"


def _label_value_dict(pairs: tuple[tuple[str, str], ...]) -> dict[str, str]:
    return dict(pairs)


def test_dane_administratora_carries_controller_and_public_id() -> None:
    snapshot = make_snapshot(public_id="AHE-2026-042")
    sections = build_sections(snapshot, controller_name=_CONTROLLER)
    labels = _label_value_dict(sections.dane_administratora)
    assert labels["Administrator danych"] == _CONTROLLER
    assert labels["Identyfikator zgłoszenia"] == "AHE-2026-042"


def test_charakter_naruszenia_contains_all_seven_labels() -> None:
    snapshot = make_snapshot()
    sections = build_sections(snapshot, controller_name=_CONTROLLER)
    labels = _label_value_dict(sections.charakter_naruszenia)
    assert set(labels.keys()) == {
        "Data zgłoszenia",
        "Data wystąpienia naruszenia",
        "Data wykrycia naruszenia",
        "Rodzaj naruszenia",
        "Przyczyna naruszenia",
        "Szczegóły przyczyny",
        "Opis naruszenia",
    }


def test_kategorie_danych_has_four_labels_and_polish_bool() -> None:
    snapshot = make_snapshot(special_categories=True)
    sections = build_sections(snapshot, controller_name=_CONTROLLER)
    labels = _label_value_dict(sections.kategorie_danych)
    assert labels["Dane szczególnych kategorii (art. 9 RODO)"] == "Tak"
    assert labels["Szacowana liczba osób, których dane dotyczą"] == "250"


def test_kategorie_danych_renders_em_dash_for_none_count() -> None:
    snapshot = make_snapshot(affected_persons_count=None)
    sections = build_sections(snapshot, controller_name=_CONTROLLER)
    labels = _label_value_dict(sections.kategorie_danych)
    assert labels["Szacowana liczba osób, których dane dotyczą"] == "—"


def test_multi_valued_breach_type_joins_with_comma_space() -> None:
    snapshot = make_snapshot(breach_type=("CONFIDENTIALITY", "INTEGRITY"))
    sections = build_sections(snapshot, controller_name=_CONTROLLER)
    labels = _label_value_dict(sections.charakter_naruszenia)
    assert labels["Rodzaj naruszenia"] == "CONFIDENTIALITY, INTEGRITY"


def test_empty_multi_value_renders_em_dash() -> None:
    snapshot = make_snapshot(potential_consequences=())
    sections = build_sections(snapshot, controller_name=_CONTROLLER)
    labels = _label_value_dict(sections.ocena_ryzyka)
    assert labels["Możliwe konsekwencje naruszenia"] == "—"


def test_ocena_ryzyka_contains_three_labels() -> None:
    snapshot = make_snapshot()
    sections = build_sections(snapshot, controller_name=_CONTROLLER)
    labels = _label_value_dict(sections.ocena_ryzyka)
    assert set(labels.keys()) == {
        "Poziom ryzyka",
        "Uzasadnienie oceny ryzyka",
        "Możliwe konsekwencje naruszenia",
    }


def test_dzialania_naprawcze_renders_polish_bools_for_notifications() -> None:
    snapshot = make_snapshot(
        supervisory_authority_notified=True,
        data_subjects_notified=False,
    )
    sections = build_sections(snapshot, controller_name=_CONTROLLER)
    labels = _label_value_dict(sections.dzialania_naprawcze)
    assert labels["Powiadomienie organu nadzorczego (UODO)"] == "Tak"
    assert labels["Powiadomienie osób, których dane dotyczą"] == "Nie"


def test_none_remedial_actions_render_em_dash() -> None:
    snapshot = make_snapshot(remedial_actions_taken=None, remedial_actions_planned=None)
    sections = build_sections(snapshot, controller_name=_CONTROLLER)
    labels = _label_value_dict(sections.dzialania_naprawcze)
    assert labels["Podjęte działania zaradcze"] == "—"
    assert labels["Planowane działania zaradcze"] == "—"


def test_iso_dates_in_charakter_naruszenia() -> None:
    snapshot = make_snapshot()
    sections = build_sections(snapshot, controller_name=_CONTROLLER)
    labels = _label_value_dict(sections.charakter_naruszenia)
    assert labels["Data zgłoszenia"].startswith("2026-05-10T12:00:00")
    assert labels["Data wystąpienia naruszenia"].startswith("2026-05-09T09:00:00")
