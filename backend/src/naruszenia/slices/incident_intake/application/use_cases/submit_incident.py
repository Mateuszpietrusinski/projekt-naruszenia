"""``submit_incident`` use case.

Validates business rules, generates the ``public_id``, computes the ENISA
risk score, persists the report, and publishes :class:`IncidentSubmitted`.

Composed from driven ports (no inheritance). Created by the public factory
:func:`make_submit_incident`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import uuid4

from naruszenia.kernel.identity.public_id import next_public_id
from naruszenia.kernel.shared_kernel.types import IncidentId, Timestamp
from naruszenia.slices.incident_intake.application.ports.driven import (
    Clock,
    EventPublisher,
    IncidentRepository,
)
from naruszenia.slices.incident_intake.application.ports.driving import (
    IncidentSubmitResult,
    NewIncidentRequest,
)
from naruszenia.slices.incident_intake.domain.entities import IncidentReport
from naruszenia.slices.incident_intake.domain.enums import BreachCause, ReportStatus
from naruszenia.slices.incident_intake.domain.events import IncidentSubmitted
from naruszenia.slices.incident_intake.domain.exceptions import (
    AnonymousReporterContactProvided,
    BreachCauseDetailMissing,
    ControllerContactRequired,
    DelayJustificationMissing,
    DpoContactRequired,
    IdentifiedReporterFieldsMissing,
    SubjectsNotificationReasonMissing,
    SupervisoryDateFuture,
    SupervisoryDateRequired,
)
from naruszenia.slices.incident_intake.domain.risk_score import compute_risk_score

__all__ = ["SubmitIncidentCallable", "make_submit_incident"]

_72H = timedelta(hours=72)


def _validate_business_rules(request: NewIncidentRequest, now: Timestamp) -> None:
    """Enforce cross-field invariants not expressible in Pydantic alone.

    Raises a subclass of :class:`IncidentValidationError` on the first
    violation encountered. Pydantic handles syntactic validation in the
    HTTP adapter; this function handles semantic rules.

    Raises:
        AnonymousReporterContactProvided: Anonymous mode with identifying fields.
        IdentifiedReporterFieldsMissing: Identified mode lacks required fields.
        DpoContactRequired: ``org_has_dpo=True`` lacks DPO name/email.
        ControllerContactRequired: ``org_has_dpo=False`` lacks controller name/email.
        DelayJustificationMissing: > 72h gap without ``notification_delay_reason``.
        BreachCauseDetailMissing: ``breach_cause = OTHER`` without detail text.
        SubjectsNotificationReasonMissing: ``subjects_notified = False`` without reason.
        SupervisoryDateRequired: ``supervisory_authority_notified=True`` and date null.
        SupervisoryDateFuture: ``supervisory_authority_notified=True`` and date > today.
    """
    if request.reporter_anonymous:
        if any(
            [
                request.reporter_first_name,
                request.reporter_last_name,
                request.reporter_email,
            ]
        ):
            raise AnonymousReporterContactProvided(
                "Zgłoszenie anonimowe nie może zawierać imienia, nazwiska ani adresu e-mail."
            )
    else:
        missing = [
            f
            for f in (
                "reporter_first_name",
                "reporter_last_name",
                "reporter_email",
                "reporter_role",
            )
            if not getattr(request, f, None)
        ]
        if missing:
            raise IdentifiedReporterFieldsMissing(
                f"Zgłoszenie identyfikowane wymaga uzupełnienia pól: {missing}."
            )

    if request.org_has_dpo:
        if not request.dpo_name or not request.dpo_email:
            raise DpoContactRequired(
                "Gdy organizacja powołała IOD, wymagane są imię i nazwisko oraz e-mail IOD."
            )
    else:
        if not request.controller_contact_name or not request.controller_contact_email:
            raise ControllerContactRequired(
                "Gdy organizacja nie powołała IOD, wymagane są imię i nazwisko oraz "
                "e-mail osoby kontaktowej u administratora."
            )

    detected_dt: datetime = datetime.combine(
        request.incident_detected_date, datetime.min.time(), tzinfo=UTC
    )
    now_dt: datetime = now
    if (now_dt - detected_dt) > _72H and not request.notification_delay_reason:
        raise DelayJustificationMissing(
            "Zgłoszenie po upływie 72h od wykrycia wymaga podania przyczyny opóźnienia."
        )

    if request.breach_cause is BreachCause.OTHER and not request.breach_cause_detail:
        raise BreachCauseDetailMissing(
            "Wybór przyczyny INNA wymaga szczegółowego opisu w polu breach_cause_detail."
        )

    if not request.subjects_notified and not request.subjects_notification_reason:
        raise SubjectsNotificationReasonMissing(
            "Brak zawiadomienia osób, których dane dotyczą, wymaga uzasadnienia."
        )

    if request.supervisory_authority_notified:
        if request.supervisory_notification_date is None:
            raise SupervisoryDateRequired(
                "Zaznaczenie zgłoszenia do organu nadzorczego wymaga podania daty zgłoszenia."
            )
        if request.supervisory_notification_date > now_dt.date():
            raise SupervisoryDateFuture(
                "Data zgłoszenia do organu nadzorczego nie może być datą przyszłą."
            )


@dataclass(frozen=True)
class _SubmitIncidentUseCase:
    """Composed use case: validate → sequence → persist → publish.

    Composed from driven ports — no inheritance hierarchy. Created once per
    request lifecycle by :func:`make_submit_incident`.
    """

    repo: IncidentRepository
    events: EventPublisher
    clock: Clock

    async def __call__(self, request: NewIncidentRequest) -> IncidentSubmitResult:
        """Execute the use case for one submission request."""
        now: Timestamp = self.clock.now()

        _validate_business_rules(request, now)

        year = now.year
        seq = await self.repo.next_sequence(year)
        public_id = next_public_id(year, seq - 1)

        risk_level = compute_risk_score(
            affected_data_categories=request.affected_data_categories,
            affected_persons_count_estimate=request.affected_persons_count_estimate,
            malicious_intent=request.malicious_intent,
            data_encrypted=request.data_encrypted,
            data_pseudonymised=request.data_pseudonymised,
            children_involved=request.children_involved,
            special_categories_art9=request.special_categories_art9,
        )

        report = IncidentReport(
            report_id=cast(IncidentId, uuid4()),
            public_id=public_id,
            report_date=now,
            report_type=request.report_type,
            status=ReportStatus.SUBMITTED,
            reporter_anonymous=request.reporter_anonymous,
            reporter_first_name=request.reporter_first_name,
            reporter_last_name=request.reporter_last_name,
            reporter_email=request.reporter_email,
            reporter_phone=request.reporter_phone,
            reporter_role=request.reporter_role,
            reporter_ip=request.reporter_ip,
            org_name=request.org_name,
            org_regon=request.org_regon,
            org_nip=request.org_nip,
            org_address=request.org_address,
            org_has_dpo=request.org_has_dpo,
            dpo_name=request.dpo_name,
            dpo_email=request.dpo_email,
            dpo_phone=request.dpo_phone,
            controller_contact_name=request.controller_contact_name,
            controller_contact_email=request.controller_contact_email,
            incident_occurred_date=request.incident_occurred_date,
            incident_occurred_time=request.incident_occurred_time,
            incident_detected_date=request.incident_detected_date,
            incident_detected_time=request.incident_detected_time,
            incident_location_system=request.incident_location_system,
            incident_summary=request.incident_summary,
            incident_description=request.incident_description,
            incident_detection_source=request.incident_detection_source,
            notification_delay_reason=request.notification_delay_reason,
            breach_type=request.breach_type,
            breach_cause=request.breach_cause,
            breach_cause_detail=request.breach_cause_detail,
            malicious_intent=request.malicious_intent,
            affected_person_categories=request.affected_person_categories,
            affected_data_categories=request.affected_data_categories,
            special_categories_art9=request.special_categories_art9,
            affected_persons_count_estimate=request.affected_persons_count_estimate,
            affected_records_count_estimate=request.affected_records_count_estimate,
            children_involved=request.children_involved,
            data_encrypted=request.data_encrypted,
            data_pseudonymised=request.data_pseudonymised,
            risk_level=risk_level,
            risk_justification=request.risk_justification,
            potential_consequences=request.potential_consequences,
            consequences_description=request.consequences_description,
            subjects_notified=request.subjects_notified,
            subjects_notification_reason=request.subjects_notification_reason,
            containment_measures=request.containment_measures,
            remediation_measures=request.remediation_measures,
            communication_with_subjects=request.communication_with_subjects,
            supervisory_authority_notified=request.supervisory_authority_notified,
            supervisory_notification_date=request.supervisory_notification_date,
            consent_data_processing=request.consent_data_processing,
            declaration_truthfulness=request.declaration_truthfulness,
            declaration_date=now,
        )

        saved = await self.repo.save(report)

        self.events.publish(
            IncidentSubmitted(
                incident_id=saved.report_id,
                public_id=saved.public_id,
                submitted_at=saved.report_date,
                reporter_anonymous=saved.reporter_anonymous,
            )
        )

        return IncidentSubmitResult(
            public_id=saved.public_id,
            status=saved.status,
            computed_risk_level=risk_level,
        )


SubmitIncidentCallable = _SubmitIncidentUseCase
"""Public type alias for the composed use case object."""


def make_submit_incident(
    *,
    repo: IncidentRepository,
    events: EventPublisher,
    clock: Clock,
) -> _SubmitIncidentUseCase:
    """Construct the composed use case from its driven ports.

    Called once at startup by the composition root; the returned object is
    stateless (frozen dataclass) and can be shared across requests.
    """
    return _SubmitIncidentUseCase(repo=repo, events=events, clock=clock)
