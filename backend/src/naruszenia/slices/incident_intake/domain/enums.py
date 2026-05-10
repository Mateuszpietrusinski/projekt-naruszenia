"""Closed-set enums for the incident-intake form.

All values are taken verbatim from ``docs/research/schema-formularza.md §2``
(slownik wartosci enumow) and mirror the field shapes used by the UODO
ZSI portal where applicable.
"""

from __future__ import annotations

from enum import StrEnum

__all__ = [
    "BreachCause",
    "BreachType",
    "DataCategory",
    "DetectionSource",
    "PersonCategory",
    "PotentialConsequence",
    "ReportStatus",
    "ReportType",
    "ReporterRole",
    "RiskLevel",
]


class ReportType(StrEnum):
    """Submission mode mirroring UODO portal field 1.A and CNIL staged-submission model."""

    PRELIMINARY = "PRELIMINARY"
    COMPLETE = "COMPLETE"
    SUPPLEMENTARY = "SUPPLEMENTARY"


class ReportStatus(StrEnum):
    """Lifecycle status of a breach report.

    Set by the system on creation (always ``SUBMITTED``); changed by admins
    in the review slice.
    """

    SUBMITTED = "SUBMITTED"
    IN_REVIEW = "IN_REVIEW"
    PENDING_INFO = "PENDING_INFO"
    ESCALATED_UODO = "ESCALATED_UODO"
    CLOSED_NO_BREACH = "CLOSED_NO_BREACH"
    CLOSED_RESOLVED = "CLOSED_RESOLVED"
    ARCHIVED = "ARCHIVED"


class ReporterRole(StrEnum):
    """Organisational role of the person submitting the report."""

    EMPLOYEE = "EMPLOYEE"
    MANAGER = "MANAGER"
    IT_STAFF = "IT_STAFF"
    DPO = "DPO"
    EXTERNAL_USER = "EXTERNAL_USER"
    CONTRACTOR = "CONTRACTOR"
    CUSTOMER = "CUSTOMER"
    OTHER = "OTHER"


class BreachType(StrEnum):
    """CIA-triad breach classification per ENISA Severity Methodology."""

    CONFIDENTIALITY = "CONFIDENTIALITY"
    INTEGRITY = "INTEGRITY"
    AVAILABILITY = "AVAILABILITY"


class BreachCause(StrEnum):
    """Root-cause taxonomy derived from NIST SP 800-61r2 + ENISA guidance."""

    MALICIOUS_EXTERNAL = "MALICIOUS_EXTERNAL"
    MALICIOUS_INTERNAL = "MALICIOUS_INTERNAL"
    HUMAN_ERROR = "HUMAN_ERROR"
    SYSTEM_FAILURE = "SYSTEM_FAILURE"
    PHYSICAL_LOSS = "PHYSICAL_LOSS"
    INADEQUATE_DISPOSAL = "INADEQUATE_DISPOSAL"
    THIRD_PARTY = "THIRD_PARTY"
    OTHER = "OTHER"


class DetectionSource(StrEnum):
    """How the breach was first discovered by the organisation."""

    INTERNAL_AUDIT = "INTERNAL_AUDIT"
    SECURITY_SYSTEM = "SECURITY_SYSTEM"
    EMPLOYEE_REPORT = "EMPLOYEE_REPORT"
    CUSTOMER_REPORT = "CUSTOMER_REPORT"
    EXTERNAL_RESEARCHER = "EXTERNAL_RESEARCHER"
    THIRD_PARTY_NOTIFICATION = "THIRD_PARTY_NOTIFICATION"
    SUPERVISORY_AUTHORITY = "SUPERVISORY_AUTHORITY"
    MEDIA = "MEDIA"
    OTHER = "OTHER"


class PersonCategory(StrEnum):
    """Categories of natural persons whose data is affected."""

    EMPLOYEES = "EMPLOYEES"
    CUSTOMERS = "CUSTOMERS"
    PATIENTS = "PATIENTS"
    STUDENTS = "STUDENTS"
    CHILDREN = "CHILDREN"
    PUBLIC = "PUBLIC"
    OTHER = "OTHER"


class DataCategory(StrEnum):
    """Categories of personal data affected; includes Art. 9 special categories."""

    IDENTIFICATION = "IDENTIFICATION"
    CONTACT = "CONTACT"
    FINANCIAL = "FINANCIAL"
    LOCATION = "LOCATION"
    BEHAVIORAL = "BEHAVIORAL"
    HEALTH = "HEALTH"
    GENETIC = "GENETIC"
    BIOMETRIC = "BIOMETRIC"
    RACIAL_ETHNIC = "RACIAL_ETHNIC"
    POLITICAL = "POLITICAL"
    RELIGIOUS = "RELIGIOUS"
    TRADE_UNION = "TRADE_UNION"
    SEXUAL = "SEXUAL"
    JUDICIAL = "JUDICIAL"
    CREDENTIALS = "CREDENTIALS"
    OTHER = "OTHER"


class RiskLevel(StrEnum):
    """ENISA severity bracket for the computed risk score."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    VERY_HIGH = "VERY_HIGH"


class PotentialConsequence(StrEnum):
    """Possible harms to data subjects per EDPB Guidelines 9/2022."""

    DISCRIMINATION = "DISCRIMINATION"
    IDENTITY_THEFT = "IDENTITY_THEFT"
    FINANCIAL_LOSS = "FINANCIAL_LOSS"
    REPUTATIONAL_DAMAGE = "REPUTATIONAL_DAMAGE"
    LOSS_OF_CONFIDENTIALITY = "LOSS_OF_CONFIDENTIALITY"
    SOCIAL_DISADVANTAGE = "SOCIAL_DISADVANTAGE"
    PHYSICAL_HARM = "PHYSICAL_HARM"
    PSYCHOLOGICAL_HARM = "PSYCHOLOGICAL_HARM"
    LOSS_OF_CONTROL = "LOSS_OF_CONTROL"
    OTHER = "OTHER"
