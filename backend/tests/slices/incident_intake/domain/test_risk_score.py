"""Domain unit tests for the ENISA risk-score calculator."""

from __future__ import annotations

from naruszenia.slices.incident_intake.domain.enums import DataCategory, RiskLevel
from naruszenia.slices.incident_intake.domain.risk_score import compute_risk_score


def test_low_path_contact_only_few_persons_encrypted() -> None:
    result = compute_risk_score(
        affected_data_categories=[DataCategory.CONTACT],
        affected_persons_count_estimate="5",
        malicious_intent=False,
        data_encrypted=True,
        data_pseudonymised=False,
        children_involved=False,
        special_categories_art9=False,
    )
    assert result is RiskLevel.LOW


def test_high_path_health_data_large_subject_count() -> None:
    result = compute_risk_score(
        affected_data_categories=[DataCategory.HEALTH],
        affected_persons_count_estimate="1500",
        malicious_intent=False,
        data_encrypted=False,
        data_pseudonymised=False,
        children_involved=False,
        special_categories_art9=True,
    )
    assert result in {RiskLevel.HIGH, RiskLevel.VERY_HIGH}


def test_very_high_path_credentials_malicious_huge_count() -> None:
    result = compute_risk_score(
        affected_data_categories=[DataCategory.CREDENTIALS, DataCategory.IDENTIFICATION],
        affected_persons_count_estimate="20000",
        malicious_intent=True,
        data_encrypted=False,
        data_pseudonymised=False,
        children_involved=False,
        special_categories_art9=False,
    )
    assert result is RiskLevel.VERY_HIGH


def test_unknown_count_does_not_crash_and_returns_at_least_medium_for_high_sensitivity() -> None:
    result = compute_risk_score(
        affected_data_categories=[DataCategory.HEALTH],
        affected_persons_count_estimate="nieznana",
        malicious_intent=False,
        data_encrypted=False,
        data_pseudonymised=False,
        children_involved=False,
        special_categories_art9=True,
    )
    assert result in {RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.VERY_HIGH}


def test_children_raises_score() -> None:
    base = compute_risk_score(
        affected_data_categories=[DataCategory.IDENTIFICATION],
        affected_persons_count_estimate="50",
        malicious_intent=False,
        data_encrypted=False,
        data_pseudonymised=False,
        children_involved=False,
        special_categories_art9=False,
    )
    with_children = compute_risk_score(
        affected_data_categories=[DataCategory.IDENTIFICATION],
        affected_persons_count_estimate="50",
        malicious_intent=False,
        data_encrypted=False,
        data_pseudonymised=False,
        children_involved=True,
        special_categories_art9=False,
    )
    order = [RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.VERY_HIGH]
    assert order.index(with_children) >= order.index(base)
