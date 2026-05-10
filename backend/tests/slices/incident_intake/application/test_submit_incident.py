"""Application-layer unit tests for ``submit_incident``.

Uses in-test fakes for the three driven ports (``IncidentRepository``,
``EventPublisher``, ``Clock``); no FastAPI, no SQLAlchemy.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import cast

import pytest

from naruszenia.kernel.shared_kernel.events import DomainEvent
from naruszenia.kernel.shared_kernel.types import Timestamp
from naruszenia.slices.incident_intake.application.use_cases.submit_incident import (
    make_submit_incident,
)
from naruszenia.slices.incident_intake.domain.entities import IncidentReport
from naruszenia.slices.incident_intake.domain.enums import (
    BreachCause,
    DataCategory,
    ReporterRole,
    ReportStatus,
    RiskLevel,
)
from naruszenia.slices.incident_intake.domain.events import IncidentSubmitted
from naruszenia.slices.incident_intake.domain.exceptions import (
    AnonymousReporterContactProvided,
    BreachCauseDetailMissing,
    DelayJustificationMissing,
    IdentifiedReporterFieldsMissing,
    SubjectsNotificationReasonMissing,
)
from tests.slices.incident_intake.conftest import FakeIncidentRequest, fake_request


@dataclass
class FakeIncidentRepository:
    """In-test stub for the ``IncidentRepository`` driven port."""

    saved: list[IncidentReport] = field(default_factory=list)
    sequences: dict[int, int] = field(default_factory=dict)

    async def save(self, report: IncidentReport) -> IncidentReport:
        self.saved.append(report)
        return report

    async def next_sequence(self, year: int) -> int:
        self.sequences[year] = self.sequences.get(year, 0) + 1
        return self.sequences[year]


@dataclass
class FakeEventPublisher:
    """In-test stub for the ``EventPublisher`` driven port."""

    published: list[DomainEvent] = field(default_factory=list)

    def publish(self, event: DomainEvent) -> None:
        self.published.append(event)


@dataclass
class FakeClock:
    """In-test stub for the ``Clock`` driven port."""

    fixed: datetime

    def now(self) -> Timestamp:
        return cast(Timestamp, self.fixed)


def _build_use_case(
    *,
    now: datetime | None = None,
) -> tuple[FakeIncidentRepository, FakeEventPublisher, FakeClock, object]:
    clock = FakeClock(fixed=now or datetime(2026, 5, 10, 12, 0, 0, tzinfo=UTC))
    repo = FakeIncidentRepository()
    events = FakeEventPublisher()
    use_case = make_submit_incident(repo=repo, events=events, clock=clock)
    return repo, events, clock, use_case


@pytest.mark.asyncio
async def test_anonymous_happy_path() -> None:
    repo, events, _, use_case = _build_use_case()
    request: FakeIncidentRequest = fake_request()

    result = await use_case(request)  # type: ignore[operator]

    assert result.status is ReportStatus.SUBMITTED
    assert result.public_id.startswith("AHE-2026-")
    assert result.public_id.endswith("-001")
    assert len(repo.saved) == 1
    assert repo.saved[0].reporter_email is None
    assert isinstance(events.published[0], IncidentSubmitted)


@pytest.mark.asyncio
async def test_identified_happy_path_persists_email() -> None:
    repo, _, _, use_case = _build_use_case()
    request = fake_request(
        reporter_anonymous=False,
        reporter_first_name="Anna",
        reporter_last_name="Kowalska",
        reporter_email="anna@example.com",
        reporter_role=ReporterRole.EMPLOYEE,
    )

    await use_case(request)  # type: ignore[operator]

    assert repo.saved[0].reporter_email == "anna@example.com"
    assert repo.saved[0].reporter_anonymous is False


@pytest.mark.asyncio
async def test_delay_justification_missing_raises() -> None:
    _, _, _, use_case = _build_use_case(now=datetime(2026, 5, 10, 12, 0, 0, tzinfo=UTC))
    request = fake_request(
        incident_detected_date=date(2026, 5, 5),  # 5 days before now
        notification_delay_reason=None,
    )
    with pytest.raises(DelayJustificationMissing):
        await use_case(request)  # type: ignore[operator]


@pytest.mark.asyncio
async def test_breach_cause_other_without_detail_raises() -> None:
    _, _, _, use_case = _build_use_case()
    request = fake_request(breach_cause=BreachCause.OTHER, breach_cause_detail=None)
    with pytest.raises(BreachCauseDetailMissing):
        await use_case(request)  # type: ignore[operator]


@pytest.mark.asyncio
async def test_anonymous_with_email_raises() -> None:
    _, _, _, use_case = _build_use_case()
    request = fake_request(reporter_anonymous=True, reporter_email="leak@example.com")
    with pytest.raises(AnonymousReporterContactProvided):
        await use_case(request)  # type: ignore[operator]


@pytest.mark.asyncio
async def test_identified_missing_email_raises() -> None:
    _, _, _, use_case = _build_use_case()
    request = fake_request(
        reporter_anonymous=False,
        reporter_first_name="Jan",
        reporter_last_name="Nowak",
        reporter_email=None,
        reporter_role=ReporterRole.EMPLOYEE,
    )
    with pytest.raises(IdentifiedReporterFieldsMissing):
        await use_case(request)  # type: ignore[operator]


@pytest.mark.asyncio
async def test_subjects_notified_false_without_reason_raises() -> None:
    _, _, _, use_case = _build_use_case()
    request = fake_request(subjects_notified=False, subjects_notification_reason=None)
    with pytest.raises(SubjectsNotificationReasonMissing):
        await use_case(request)  # type: ignore[operator]


@pytest.mark.asyncio
async def test_sequence_increments_within_year() -> None:
    repo, _, _, use_case = _build_use_case()
    first = await use_case(fake_request())  # type: ignore[operator]
    second = await use_case(fake_request())  # type: ignore[operator]
    assert first.public_id.endswith("-001")
    assert second.public_id.endswith("-002")
    assert len(repo.saved) == 2


@pytest.mark.asyncio
async def test_risk_score_high_for_health_data() -> None:
    _, _, _, use_case = _build_use_case()
    request = fake_request(
        affected_data_categories=[DataCategory.HEALTH],
        affected_persons_count_estimate="1500",
        special_categories_art9=True,
        data_encrypted=False,
        data_pseudonymised=False,
    )
    result = await use_case(request)  # type: ignore[operator]
    assert result.computed_risk_level in {RiskLevel.HIGH, RiskLevel.VERY_HIGH}


@pytest.mark.asyncio
async def test_same_day_detection_does_not_require_reason() -> None:
    now = datetime(2026, 5, 10, 12, 0, 0, tzinfo=UTC)
    _, _, _, use_case = _build_use_case(now=now)
    request = fake_request(
        incident_detected_date=date(2026, 5, 10),  # ~12h gap; well under 72h
        notification_delay_reason=None,
    )
    # Should not raise
    await use_case(request)  # type: ignore[operator]
