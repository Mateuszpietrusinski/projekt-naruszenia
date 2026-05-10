"""Pure ENISA Severity score calculator.

Implements a simplified DPC x EI x CB model from the ENISA Personal Data
Breach Severity Methodology (see ``docs/research/regulacje.md §6`` and
``docs/research/schema-formularza.md §G``). The result is advisory: the
reporter may override with a written ``risk_justification``; the DPO has the
final classification authority per EDPB Guidelines 9/2022.
"""

from __future__ import annotations

from naruszenia.slices.incident_intake.domain.enums import DataCategory, RiskLevel

__all__ = ["compute_risk_score"]


_HIGH_SENSITIVITY_CATEGORIES: frozenset[DataCategory] = frozenset(
    {
        DataCategory.HEALTH,
        DataCategory.GENETIC,
        DataCategory.BIOMETRIC,
        DataCategory.RACIAL_ETHNIC,
        DataCategory.POLITICAL,
        DataCategory.RELIGIOUS,
        DataCategory.TRADE_UNION,
        DataCategory.SEXUAL,
        DataCategory.JUDICIAL,
        DataCategory.FINANCIAL,
        DataCategory.CREDENTIALS,
    }
)

_VERY_HIGH_SENSITIVITY_CATEGORIES: frozenset[DataCategory] = frozenset(
    {
        DataCategory.HEALTH,
        DataCategory.GENETIC,
        DataCategory.BIOMETRIC,
        DataCategory.CREDENTIALS,
    }
)


def compute_risk_score(
    *,
    affected_data_categories: list[DataCategory],
    affected_persons_count_estimate: str,
    malicious_intent: bool,
    data_encrypted: bool,
    data_pseudonymised: bool,
    children_involved: bool,
    special_categories_art9: bool,
) -> RiskLevel:
    """Return an indicative ENISA Severity-derived :class:`RiskLevel`.

    The calculation follows DPC (data processing context) x EI (ease of
    identification) x CB (circumstances of breach). Brackets:

    * score < 2.0   → ``LOW``
    * 2.0-3.0       → ``MEDIUM``
    * > 3.0-4.0     → ``HIGH``
    * > 4.0         → ``VERY_HIGH``

    Args:
        affected_data_categories: Categories present in the breach.
        affected_persons_count_estimate: Either an integer string or
            ``"nieznana"`` (unknown). Larger counts raise CB.
        malicious_intent: Adds 0.75 to CB when True.
        data_encrypted: When True (and not pseudonymised separately), the
            CB does not get the +0.5 plaintext penalty.
        data_pseudonymised: Same logic as ``data_encrypted`` for the
            plaintext penalty.
        children_involved: Adds 0.5 to CB when True.
        special_categories_art9: Forces DPC to 4.0 even when the data
            categories list is empty of Art. 9 entries (defensive).

    Returns:
        The computed :class:`RiskLevel` bracket.
    """
    data_cats = set(affected_data_categories)

    if data_cats & _VERY_HIGH_SENSITIVITY_CATEGORIES or special_categories_art9:
        dpc = 4.0
    elif data_cats & _HIGH_SENSITIVITY_CATEGORIES:
        dpc = 3.0
    elif DataCategory.LOCATION in data_cats or DataCategory.BEHAVIORAL in data_cats:
        dpc = 2.0
    else:
        dpc = 1.0

    if DataCategory.IDENTIFICATION in data_cats or DataCategory.CREDENTIALS in data_cats:
        ei = 3.0
    elif DataCategory.CONTACT in data_cats:
        ei = 2.0
    else:
        ei = 1.0

    cb = 1.0
    if malicious_intent:
        cb += 0.75
    if not data_encrypted and not data_pseudonymised:
        cb += 0.5
    if children_involved:
        cb += 0.5

    try:
        count = int(affected_persons_count_estimate)
    except ValueError:
        cb += 0.5
    else:
        if count > 10_000:
            cb += 0.75
        elif count > 1_000:
            cb += 0.5
        elif count > 100:
            cb += 0.25

    # Strong encryption with the controller retaining the key materially reduces
    # effective risk (see regulacje.md "Art. 34 ust. 3 wyjątki").
    if data_encrypted:
        cb *= 0.5

    score = dpc * ei * cb

    if score > 4.0:
        return RiskLevel.VERY_HIGH
    if score > 3.0:
        return RiskLevel.HIGH
    if score >= 2.0:
        return RiskLevel.MEDIUM
    return RiskLevel.LOW
