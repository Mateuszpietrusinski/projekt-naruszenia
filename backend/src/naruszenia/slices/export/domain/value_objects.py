"""Value objects for the export slice.

Four frozen dataclasses describe the data shapes flowing through this
slice's domain. No third-party imports — these objects are pure Python.
Enum values come in as ``str`` so the slice does NOT depend on
``slices/incident_intake/domain/enums``.
"""

from __future__ import annotations

from dataclasses import dataclass

from naruszenia.kernel.shared_kernel.types import Timestamp

__all__ = [
    "IncidentExportRow",
    "IncidentSnapshot",
    "UodoDraftDocument",
    "UodoDraftSections",
]


@dataclass(frozen=True)
class IncidentSnapshot:
    """Flat read-projection of one incident for export purposes.

    Owned by the export slice — adapters in wiring materialise this from
    ``incident_table`` so the slice never imports the intake
    ``IncidentReport`` entity. Fields cover every column needed by both the
    CSV row projection (PRD-014) and the UODO ZSI PDF sections (PRD-015).

    Multi-valued enums (``breach_type``, ``person_categories``,
    ``data_categories``, ``potential_consequences``) are exposed as
    ``tuple[str, ...]`` of enum *values*, not the enum types themselves,
    so the slice has no compile-time dependency on intake's enum module.

    Attributes:
        public_id: Human-friendly id (``AHE-YYYY-NNN``).
        status: ``ReportStatus`` value as a string.
        report_type: ``ReportType`` value (``ANONYMOUS`` / ``IDENTIFIED``).
        report_date: UTC submission timestamp.
        incident_occurred_date: When the incident actually happened, if known.
        discovery_date: When the controller became aware, if recorded.
        reporter_email: Email or ``None`` (anonymous / missing).
        affected_persons_count: Estimate, ``None`` when unknown.
        person_categories: Affected person categories (multi-value).
        data_categories: Affected data categories (multi-value).
        special_categories: ``True`` if Art. 9 special-category data involved.
        breach_type: One or more breach types (CONFIDENTIALITY / INTEGRITY /
            AVAILABILITY).
        breach_cause: Closed enum value as string.
        breach_cause_detail: Free-text detail; may be empty.
        description: Narrative description of the incident.
        risk_level: ``LOW`` / ``MEDIUM`` / ``HIGH`` etc., as string.
        risk_justification: Free-text reasoning for ``risk_level``.
        potential_consequences: Multi-value consequence categories.
        remedial_actions_taken: Free text; ``None`` when blank.
        remedial_actions_planned: Free text; ``None`` when blank.
        supervisory_authority_notified: ``True`` when the controller has
            notified UODO.
        data_subjects_notified: ``True`` when affected subjects have been
            informed (Art. 34).
    """

    public_id: str
    status: str
    report_type: str
    report_date: Timestamp
    incident_occurred_date: Timestamp | None
    discovery_date: Timestamp | None
    reporter_email: str | None
    affected_persons_count: int | None
    person_categories: tuple[str, ...]
    data_categories: tuple[str, ...]
    special_categories: bool
    breach_type: tuple[str, ...]
    breach_cause: str
    breach_cause_detail: str | None
    description: str
    risk_level: str
    risk_justification: str
    potential_consequences: tuple[str, ...]
    remedial_actions_taken: str | None
    remedial_actions_planned: str | None
    supervisory_authority_notified: bool
    data_subjects_notified: bool


@dataclass(frozen=True)
class IncidentExportRow:
    """One CSV row in PRD-014 column order.

    Built from an :class:`IncidentSnapshot` via
    :func:`row_from_snapshot`. ``reporter_email`` is the literal
    ``"[anonymous]"`` for anonymous reports. ``breach_type`` is a
    semicolon-joined string when multi-valued.

    Attributes:
        public_id: Public id, e.g. ``AHE-2026-001``.
        status: Status value as string.
        report_type: Report type value as string.
        report_date: ISO-8601 UTC timestamp string.
        incident_occurred_date: ISO-8601 UTC timestamp or empty string.
        reporter_email: Email or the literal ``"[anonymous]"``.
        affected_persons_count: Integer as string, or empty when ``None``.
        breach_type: Semicolon-joined breach types.
        risk_level: Risk-level value as string.
        supervisory_authority_notified: ``"true"`` / ``"false"``.
    """

    public_id: str
    status: str
    report_type: str
    report_date: str
    incident_occurred_date: str
    reporter_email: str
    affected_persons_count: str
    breach_type: str
    risk_level: str
    supervisory_authority_notified: str


@dataclass(frozen=True)
class UodoDraftSections:
    """Five UODO ZSI sections, each as an ordered list of label/value pairs.

    Labels are Polish (UODO form language). Values are pre-formatted strings
    — the template performs NO data transformation; it only renders.

    Attributes:
        dane_administratora: Controller + DPO contact section.
        charakter_naruszenia: Nature-of-breach section (dates, types, cause).
        kategorie_danych: Data-and-subject categories section.
        ocena_ryzyka: Risk-assessment section.
        dzialania_naprawcze: Remedial-actions section.
    """

    dane_administratora: tuple[tuple[str, str], ...]
    charakter_naruszenia: tuple[tuple[str, str], ...]
    kategorie_danych: tuple[tuple[str, str], ...]
    ocena_ryzyka: tuple[tuple[str, str], ...]
    dzialania_naprawcze: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class UodoDraftDocument:
    """The full input to :meth:`PdfRenderer.render`.

    ``app_name`` and ``controller_name`` come from kernel ``Settings`` via
    the composition root; ``generated_at`` is taken from the slice's
    ``Clock`` port.

    Attributes:
        public_id: The incident public id this draft is for.
        app_name: Display name of the application (footer).
        controller_name: Controller / organisation name (section A).
        generated_at: UTC timestamp the draft was generated at.
        sections: The five UODO ZSI sections.
    """

    public_id: str
    app_name: str
    controller_name: str
    generated_at: Timestamp
    sections: UodoDraftSections
