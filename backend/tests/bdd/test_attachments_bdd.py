"""BDD binding for ``attachments.feature`` (chore-quality-pass P1.8).

Step definitions live in this module per pytest-bdd 8 conventions. The
HTTP layer is exercised via :class:`fastapi.testclient.TestClient`
against a FastAPI app built per scenario with the slice's real HTTP
router and in-memory fakes from
``tests/slices/attachments/conftest.py``. The kernel ``AuditLog`` is
satisfied by the slice's :class:`FakeAuditLog` so we can assert on the
exact ``event_type`` values written by ``upload_attachment``,
``download_attachment``, and ``hide_attachment``.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from io import BytesIO
from typing import Any, cast

import pytest
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when

from naruszenia.kernel.observability.audit_event import AuditEntry, AuditEventType
from naruszenia.kernel.shared_kernel.types import (
    AttachmentId,
    IncidentId,
    UserId,
)
from naruszenia.slices.attachments.adapters.driving.http import (
    AttachmentsConfig,
    AttachmentsDependencies,
    build_attachments_router,
)
from naruszenia.slices.attachments.application.use_cases.download_attachment import (
    make_download_attachment,
)
from naruszenia.slices.attachments.application.use_cases.hide_attachment import (
    make_hide_attachment,
)
from naruszenia.slices.attachments.application.use_cases.list_attachments import (
    make_list_attachments,
)
from naruszenia.slices.attachments.application.use_cases.upload_attachment import (
    make_upload_attachment,
)
from naruszenia.slices.attachments.domain.value_objects import UploadConstraints
from tests.slices.attachments.conftest import (
    FakeAttachmentRepository,
    FakeAuditLog,
    FakeClock,
    FakeFileStorage,
    FakeIncidentLookup,
    FakeMimeValidator,
    make_admin_id,
)

pytestmark = pytest.mark.bdd
scenarios("attachments.feature")


# --- Per-scenario state -----------------------------------------------------


@dataclass
class _State:
    """Mutable scenario-wide context."""

    repo: FakeAttachmentRepository = field(default_factory=FakeAttachmentRepository)
    storage: FakeFileStorage = field(default_factory=FakeFileStorage)
    mime: FakeMimeValidator = field(
        default_factory=lambda: FakeMimeValidator(forced="application/pdf")
    )
    audit: FakeAuditLog = field(default_factory=FakeAuditLog)
    clock: FakeClock = field(default_factory=FakeClock)
    incidents: FakeIncidentLookup = field(default_factory=FakeIncidentLookup)
    constraints: UploadConstraints | None = None
    send_auth_header: bool = True
    actor: UserId = field(default_factory=make_admin_id)
    incident_id: IncidentId | None = None
    incident_public_id: str = "AHE-2026-042"
    response: Any = None
    response_json: Any = None
    last_attachment_id: AttachmentId | None = None
    audit_count_before: int = 0


_DEFAULT_ALLOWED = frozenset(
    {
        "application/pdf",
        "image/png",
        "image/jpeg",
        "text/plain",
        "text/csv",
    }
)


def _default_constraints() -> UploadConstraints:
    """Return the default ``UploadConstraints`` matching the spec."""
    return UploadConstraints(
        max_size_bytes=10 * 1024 * 1024,
        allowed_mimes=_DEFAULT_ALLOWED,
        max_files_per_incident=5,
    )


def _require_admin_factory(actor: UserId) -> Callable[..., Awaitable[UserId]]:
    """Build a bearer-token guard that yields ``actor`` for valid headers."""
    bearer = HTTPBearer(auto_error=False)

    async def require_admin(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    ) -> UserId:
        if credentials is None or not credentials.credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="missing_or_invalid_token",
            )
        return actor

    return require_admin


def _build_client(state: _State) -> TestClient:
    """Build a fresh FastAPI app + TestClient for the current state."""
    if state.constraints is None:
        state.constraints = _default_constraints()
    upload_uc = make_upload_attachment(
        repo=state.repo,
        storage=state.storage,
        mime_validator=state.mime,
        audit_log=state.audit,
        clock=state.clock,
        incidents=state.incidents,
        constraints=state.constraints,
    )
    list_uc = make_list_attachments(repo=state.repo, incidents=state.incidents)
    download_uc = make_download_attachment(
        repo=state.repo,
        storage=state.storage,
        audit_log=state.audit,
        incidents=state.incidents,
    )
    hide_uc = make_hide_attachment(
        repo=state.repo,
        audit_log=state.audit,
        incidents=state.incidents,
    )
    deps = AttachmentsDependencies(
        upload=upload_uc,
        list_=list_uc,
        download=download_uc,
        hide=hide_uc,
        require_admin=_require_admin_factory(state.actor),
    )
    app = FastAPI()
    app.include_router(build_attachments_router(deps, AttachmentsConfig(), limiter=None))
    return TestClient(app, raise_server_exceptions=True)


@pytest.fixture
def state() -> _State:
    return _State()


@pytest.fixture
def client(state: _State) -> TestClient:
    return _build_client(state)


def _auth_headers(state: _State) -> dict[str, str]:
    return {"Authorization": "Bearer fake-admin-token"} if state.send_auth_header else {}


# --- Given steps ------------------------------------------------------------


@given(parsers.parse('a stored incident "{public_id}"'))
def given_stored_incident(state: _State, public_id: str) -> None:
    state.incident_public_id = public_id
    state.incident_id = cast(IncidentId, uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"))
    state.incidents.mapping[public_id] = state.incident_id


@given("an authenticated admin uploads to that incident")
def given_authenticated_admin(state: _State) -> None:
    state.send_auth_header = True


@given(parsers.parse('the MIME detector returns "{mime}"'))
def given_mime_detector(state: _State, mime: str) -> None:
    state.mime.forced = mime


@given(parsers.parse("the upload constraints allow {count:d} files per incident at {mb:d} MB each"))
def given_constraints(state: _State, count: int, mb: int) -> None:
    state.constraints = UploadConstraints(
        max_size_bytes=mb * 1024 * 1024,
        allowed_mimes=_DEFAULT_ALLOWED,
        max_files_per_incident=count,
    )


@given(parsers.parse("the incident already has {count:d} attachments"))
def given_existing_attachments(state: _State, count: int) -> None:
    """Pre-seed ``count`` attachments so the next upload trips the cap."""
    assert state.incident_id is not None
    for i in range(count):
        att_id = cast(AttachmentId, uuid.uuid4())
        # Use the upload use case path's invariants directly to avoid
        # going through the HTTP layer and consuming auth headers.
        from naruszenia.slices.attachments.domain.entities import Attachment

        state.repo.saved.append(
            Attachment(
                id=att_id,
                incident_id=state.incident_id,
                filename_original=f"prior-{i}.pdf",
                filename_stored=f"{state.incident_id}/{uuid.uuid4()}.pdf",
                mime_type="application/pdf",
                size_bytes=100,
                uploaded_by=state.actor,
                uploaded_at=state.clock.now(),
                is_hidden=False,
            )
        )


@given(
    parsers.parse('the admin uploads a {size:d}-byte file "{filename}" with content-type "{ctype}"')
)
def given_admin_uploads_setup(
    state: _State,
    client: TestClient,
    size: int,
    filename: str,
    ctype: str,
) -> None:
    """Perform a happy-path upload as part of the Given prologue."""
    body = b"x" * size
    files = {"file": (filename, BytesIO(body), ctype)}
    resp = client.post(
        f"/api/incidents/{state.incident_public_id}/attachments",
        files=files,
        headers=_auth_headers(state),
    )
    assert resp.status_code == 201, resp.text
    state.response = resp
    state.response_json = resp.json()
    state.last_attachment_id = cast(AttachmentId, uuid.UUID(state.response_json["id"]))
    state.audit_count_before = len(state.audit.entries)


@given("the admin has hidden the attachment")
def given_admin_has_hidden(state: _State, client: TestClient) -> None:
    """Issue a PATCH that hides the attachment, then reset the audit baseline."""
    assert state.last_attachment_id is not None
    resp = client.patch(
        f"/api/incidents/{state.incident_public_id}/attachments/{state.last_attachment_id}",
        content=json.dumps({"is_hidden": True}),
        headers={**_auth_headers(state), "Content-Type": "application/json"},
    )
    assert resp.status_code == 200, resp.text
    state.audit_count_before = len(state.audit.entries)


# --- When steps -------------------------------------------------------------


@when(
    parsers.parse('the admin POSTs a {size:d}-byte file "{filename}" with content-type "{ctype}"')
)
def when_admin_posts(
    state: _State,
    client: TestClient,
    size: int,
    filename: str,
    ctype: str,
) -> None:
    state.audit_count_before = len(state.audit.entries)
    body = b"x" * size
    files = {"file": (filename, BytesIO(body), ctype)}
    state.response = client.post(
        f"/api/incidents/{state.incident_public_id}/attachments",
        files=files,
        headers=_auth_headers(state),
    )
    try:
        state.response_json = state.response.json()
    except ValueError:
        state.response_json = None


@when(parsers.parse('the admin POSTs an upload with traversal public_id "{traversal}"'))
def when_traversal(state: _State, client: TestClient, traversal: str) -> None:
    """POST to a URL whose path segment contains ``..`` traversal markers.

    The HTTP layer's ``_public_id_param`` guard short-circuits these with a
    400. We never reach the use case so no audit row is written.
    """
    state.audit_count_before = len(state.audit.entries)
    body = b"x" * 256
    files = {"file": ("evidence.pdf", BytesIO(body), "application/pdf")}
    # TestClient normalises ``..`` segments in the URL path; we use ``params``
    # to pass the literal traversal as a URL-encoded path-like value via the
    # router prefix. Simulating the exact attack surface: a public_id whose
    # value contains ``..`` triggers ``_public_id_param`` → 400.
    state.response = client.post(
        f"/api/incidents/{traversal}/attachments",
        files=files,
        headers=_auth_headers(state),
    )
    try:
        state.response_json = state.response.json()
    except ValueError:
        state.response_json = None


@when("the admin downloads the just-uploaded attachment")
def when_admin_downloads(state: _State, client: TestClient) -> None:
    """GET the download endpoint for the most-recently uploaded attachment."""
    assert state.last_attachment_id is not None
    state.audit_count_before = len(state.audit.entries)
    state.response = client.get(
        f"/api/incidents/{state.incident_public_id}/attachments/{state.last_attachment_id}/download",
        headers=_auth_headers(state),
    )


@when(parsers.parse("the admin PATCHes the attachment with is_hidden {flag}"))
def when_admin_patches(state: _State, client: TestClient, flag: str) -> None:
    """PATCH ``is_hidden`` on the most-recently uploaded attachment."""
    assert state.last_attachment_id is not None
    state.audit_count_before = len(state.audit.entries)
    is_hidden = flag.strip().lower() == "true"
    state.response = client.patch(
        f"/api/incidents/{state.incident_public_id}/attachments/{state.last_attachment_id}",
        content=json.dumps({"is_hidden": is_hidden}),
        headers={**_auth_headers(state), "Content-Type": "application/json"},
    )
    try:
        state.response_json = state.response.json()
    except ValueError:
        state.response_json = None


# --- Then steps -------------------------------------------------------------


@then(parsers.parse("the attachment response status code is {code:d}"))
def then_status(state: _State, code: int) -> None:
    assert state.response.status_code == code, state.response.text


@then(parsers.parse('the attachment response body field "{field}" equals "{value}"'))
def then_body_field_str(state: _State, field: str, value: str) -> None:
    assert state.response_json is not None
    assert state.response_json[field] == value


@then(parsers.parse('the attachment response body field "{field}" equals true'))
def then_body_field_true(state: _State, field: str) -> None:
    assert state.response_json is not None
    assert state.response_json[field] is True


@then(parsers.parse('the attachment response body field "{field}" equals false'))
def then_body_field_false(state: _State, field: str) -> None:
    assert state.response_json is not None
    assert state.response_json[field] is False


@then(parsers.parse('the attachment response body contains "{needle}"'))
def then_body_contains(state: _State, needle: str) -> None:
    assert needle in state.response.text


@then(parsers.parse('the attachment response header "{name}" equals "{value}"'))
def then_header_equals(state: _State, name: str, value: str) -> None:
    assert state.response.headers[name.lower()] == value


@then(parsers.parse('the attachment response header "{name}" contains "{needle}"'))
def then_header_contains(state: _State, name: str, needle: str) -> None:
    assert needle in state.response.headers[name.lower()]


@then(parsers.parse("exactly {count:d} attachment row exists for that incident"))
def then_one_attachment_row(state: _State, count: int) -> None:
    assert state.incident_id is not None
    rows = [a for a in state.repo.saved if a.incident_id == state.incident_id]
    assert len(rows) == count, len(rows)


@then("no attachment row exists for that incident")
def then_no_row(state: _State) -> None:
    assert state.incident_id is not None
    rows = [a for a in state.repo.saved if a.incident_id == state.incident_id]
    assert len(rows) == 0, len(rows)


@then(parsers.parse('exactly one attachment audit_event of type "{event_type}" is written'))
def then_one_audit_event_after(state: _State, event_type: str) -> None:
    new_entries: list[AuditEntry] = state.audit.entries[state.audit_count_before :]
    matching = [e for e in new_entries if e.event_type == AuditEventType(event_type)]
    assert len(matching) == 1, (
        event_type,
        [e.event_type.value for e in new_entries],
    )


@then("no attachment audit_event is written")
def then_no_audit_after(state: _State) -> None:
    new_entries = state.audit.entries[state.audit_count_before :]
    assert new_entries == [], [e.event_type.value for e in new_entries]


# --- P1.6 first-class ATTACHMENT_DOWNLOADED assertions ----------------------


def _last_download_entry(state: _State) -> AuditEntry:
    """Return the latest entry written by the download use case."""
    new_entries = state.audit.entries[state.audit_count_before :]
    assert new_entries, "no audit entries written after the download call"
    return new_entries[-1]


@then(parsers.parse('the appended download audit_event has event_type "{event_type}"'))
def then_download_event_type(state: _State, event_type: str) -> None:
    entry = _last_download_entry(state)
    assert entry.event_type == AuditEventType(event_type), entry.event_type.value


@then(parsers.parse('the appended download audit_event payload has key "{key}"'))
def then_download_payload_has_key(state: _State, key: str) -> None:
    entry = _last_download_entry(state)
    assert (entry.payload or {}).get(key) is not None, list((entry.payload or {}).keys())


@then(parsers.parse('the appended download audit_event payload does not have key "{key}"'))
def then_download_payload_lacks_key(state: _State, key: str) -> None:
    entry = _last_download_entry(state)
    assert key not in (entry.payload or {}), list((entry.payload or {}).keys())
