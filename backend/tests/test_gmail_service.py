"""Focused Gmail send safety tests with provider calls mocked."""

from datetime import datetime, timedelta, timezone
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
import uuid

import pytest

from app.schemas.gmail import GmailSendPreview
from app.models.gmail_connection import GmailConnection
from app.models.user_profile import UserProfile
from app.services import gmail_service


def _settings(*, demo_mode: bool, recipient: str | None = None) -> SimpleNamespace:
    return SimpleNamespace(
        OUTREACH_DEMO_MODE=demo_mode,
        OUTREACH_DEMO_RECIPIENT_EMAIL=recipient,
    )


def test_demo_mode_allows_only_the_configured_test_inbox(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        gmail_service,
        "get_settings",
        lambda: _settings(demo_mode=True, recipient="demo@example.com"),
    )

    assert gmail_service._demo_recipient_allowed("DEMO@example.com") == (True, None)
    allowed, message = gmail_service._demo_recipient_allowed("founder@example.com")
    assert allowed is False
    assert "demo@example.com" in message


@pytest.mark.asyncio
async def test_send_approved_draft_calls_gmail_once(monkeypatch: pytest.MonkeyPatch) -> None:
    draft_id = __import__("uuid").uuid4()
    founder_id = __import__("uuid").uuid4()
    startup_id = __import__("uuid").uuid4()
    preview = GmailSendPreview(
        generated_email_id=draft_id,
        founder_id=founder_id,
        startup_id=startup_id,
        founder_name="Demo Founder",
        startup_name="Demo Startup",
        recipient="demo@example.com",
        subject="A safe test",
        body="Test body",
        demo_mode=True,
        send_allowed=True,
    )
    monkeypatch.setattr(gmail_service, "send_preview", AsyncMock(return_value=preview))
    monkeypatch.setattr(gmail_service, "_profile", AsyncMock(return_value=SimpleNamespace(id=__import__("uuid").uuid4())))
    monkeypatch.setattr(gmail_service, "_credentials", AsyncMock(return_value=object()))
    monkeypatch.setattr(gmail_service, "get_settings", lambda: _settings(demo_mode=True, recipient="demo@example.com"))

    provider = Mock()
    provider.users.return_value.messages.return_value.send.return_value.execute.return_value = {"id": "provider-message-1"}
    gmail_builder = Mock(return_value=provider)
    monkeypatch.setattr(gmail_service, "_gmail_service", gmail_builder)

    def add(row):
        row.id = __import__("uuid").uuid4()

    db = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: None)),
        add=Mock(side_effect=add),
        flush=AsyncMock(),
        commit=AsyncMock(),
        refresh=AsyncMock(side_effect=lambda row: setattr(row, "created_at", datetime.now(timezone.utc))),
    )

    result = await gmail_service.send_approved_draft(db, draft_id, __import__("uuid").uuid4())

    assert result.status == "sent"
    assert result.provider_message_id == "provider-message-1"
    provider.users.return_value.messages.return_value.send.assert_called_once()


@pytest.mark.asyncio
async def test_duplicate_approved_draft_never_calls_gmail(monkeypatch: pytest.MonkeyPatch) -> None:
    draft_id = __import__("uuid").uuid4()
    preview = GmailSendPreview(
        generated_email_id=draft_id,
        founder_id=__import__("uuid").uuid4(),
        startup_id=__import__("uuid").uuid4(),
        founder_name="Demo Founder",
        startup_name="Demo Startup",
        recipient="demo@example.com",
        subject="A safe test",
        body="Test body",
        demo_mode=True,
        send_allowed=True,
    )
    monkeypatch.setattr(gmail_service, "send_preview", AsyncMock(return_value=preview))
    monkeypatch.setattr(gmail_service, "_profile", AsyncMock(return_value=SimpleNamespace(id=__import__("uuid").uuid4())))
    provider = Mock()
    monkeypatch.setattr(gmail_service, "_gmail_service", provider)
    db = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: object())),
        add=Mock(),
        flush=AsyncMock(),
        commit=AsyncMock(),
    )

    with pytest.raises(Exception, match="already been sent"):
        await gmail_service.send_approved_draft(db, draft_id, __import__("uuid").uuid4())

    provider.users.assert_not_called()


@pytest.mark.asyncio
async def test_record_compose_opened_transitions_approved_draft_to_queued(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    draft_id = uuid.uuid4()
    preview = GmailSendPreview(
        generated_email_id=draft_id,
        founder_id=uuid.uuid4(),
        startup_id=uuid.uuid4(),
        founder_name="Demo Founder",
        startup_name="Demo Startup",
        recipient="demo@example.com",
        subject="Compose this",
        body="Body",
        demo_mode=True,
        send_allowed=True,
    )
    monkeypatch.setattr(gmail_service, "send_preview", AsyncMock(return_value=preview))
    monkeypatch.setattr(gmail_service, "_profile", AsyncMock(return_value=SimpleNamespace(id=uuid.uuid4())))

    def add(row):
        row.id = uuid.uuid4()

    db = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: None)),
        add=Mock(side_effect=add),
        commit=AsyncMock(),
        refresh=AsyncMock(side_effect=lambda row: setattr(row, "created_at", datetime.now(timezone.utc))),
    )

    result = await gmail_service.record_compose_opened(db, draft_id, uuid.uuid4())

    assert result.status == "queued"
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_record_compose_opened_is_idempotent_for_existing_queue(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    draft_id = uuid.uuid4()
    preview = GmailSendPreview(
        generated_email_id=draft_id,
        founder_id=uuid.uuid4(),
        startup_id=uuid.uuid4(),
        founder_name="Demo Founder",
        startup_name="Demo Startup",
        recipient="demo@example.com",
        subject="Compose this",
        body="Body",
        demo_mode=True,
        send_allowed=True,
    )
    existing = SimpleNamespace(
        id=uuid.uuid4(), generated_email_id=draft_id, founder_id=preview.founder_id,
        startup_id=preview.startup_id, founder_email_id=uuid.uuid4(), to_email=preview.recipient,
        subject_snapshot=preview.subject, body_snapshot=preview.body, status="queued",
        provider_message_id=None, sent_at=None, replied_at=None, error_message=None,
        created_at=datetime.now(timezone.utc),
    )
    monkeypatch.setattr(gmail_service, "send_preview", AsyncMock(return_value=preview))
    monkeypatch.setattr(gmail_service, "_profile", AsyncMock(return_value=SimpleNamespace(id=uuid.uuid4())))
    db = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: existing)),
        add=Mock(), commit=AsyncMock(), refresh=AsyncMock(),
    )

    result = await gmail_service.record_compose_opened(db, draft_id, uuid.uuid4())

    assert result.id == existing.id
    assert result.status == "queued"
    db.add.assert_not_called()


@pytest.mark.asyncio
async def test_explicit_demo_recipient_is_used_and_recorded_in_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    draft_id = uuid.uuid4()
    founder_id = uuid.uuid4()
    startup_id = uuid.uuid4()
    founder_email_id = uuid.uuid4()
    draft = SimpleNamespace(
        id=draft_id,
        status="approved",
        founder_id=founder_id,
        startup_id=startup_id,
        founder=SimpleNamespace(name="Real Founder"),
        startup=SimpleNamespace(name="Real Startup"),
        subject="Safe demo",
        body="Demo body",
    )
    founder_email = SimpleNamespace(id=founder_email_id, founder_id=founder_id, email="founder@example.com")
    execute_results = iter([
        SimpleNamespace(scalar_one_or_none=lambda: draft),
        SimpleNamespace(scalar_one_or_none=lambda: founder_email),
    ])
    db = SimpleNamespace(execute=AsyncMock(side_effect=lambda _query: next(execute_results)))
    monkeypatch.setattr(
        gmail_service,
        "get_settings",
        lambda: _settings(demo_mode=True, recipient="demo@example.com"),
    )

    preview = await gmail_service.send_preview(
        db, draft_id, founder_email_id, use_demo_recipient=True
    )

    assert preview.send_allowed is True
    assert preview.recipient == "demo@example.com"
    assert preview.founder_name == "Real Founder"


@pytest.mark.asyncio
async def test_missing_demo_recipient_configuration_blocks_explicit_selection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    draft_id = uuid.uuid4()
    founder_id = uuid.uuid4()
    founder_email_id = uuid.uuid4()
    draft = SimpleNamespace(
        id=draft_id,
        status="approved",
        founder_id=founder_id,
        startup_id=uuid.uuid4(),
        founder=SimpleNamespace(name="Real Founder"),
        startup=SimpleNamespace(name="Real Startup"),
        subject="Safe demo",
        body="Demo body",
    )
    founder_email = SimpleNamespace(id=founder_email_id, founder_id=founder_id, email="founder@example.com")
    execute_results = iter([
        SimpleNamespace(scalar_one_or_none=lambda: draft),
        SimpleNamespace(scalar_one_or_none=lambda: founder_email),
    ])
    db = SimpleNamespace(execute=AsyncMock(side_effect=lambda _query: next(execute_results)))
    monkeypatch.setattr(gmail_service, "get_settings", lambda: _settings(demo_mode=True))

    preview = await gmail_service.send_preview(
        db, draft_id, founder_email_id, use_demo_recipient=True
    )

    assert preview.send_allowed is False
    assert preview.recipient == "founder@example.com"
    assert "OUTREACH_DEMO_RECIPIENT_EMAIL" in preview.restriction_message


@pytest.mark.asyncio
async def test_invalid_demo_recipient_configuration_blocks_explicit_selection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    draft_id = uuid.uuid4()
    founder_id = uuid.uuid4()
    founder_email_id = uuid.uuid4()
    draft = SimpleNamespace(
        id=draft_id,
        status="approved",
        founder_id=founder_id,
        startup_id=uuid.uuid4(),
        founder=SimpleNamespace(name="Real Founder"),
        startup=SimpleNamespace(name="Real Startup"),
        subject="Safe demo",
        body="Demo body",
    )
    founder_email = SimpleNamespace(id=founder_email_id, founder_id=founder_id, email="founder@example.com")
    execute_results = iter([
        SimpleNamespace(scalar_one_or_none=lambda: draft),
        SimpleNamespace(scalar_one_or_none=lambda: founder_email),
    ])
    db = SimpleNamespace(execute=AsyncMock(side_effect=lambda _query: next(execute_results)))
    monkeypatch.setattr(
        gmail_service,
        "get_settings",
        lambda: _settings(demo_mode=True, recipient="not-an-email"),
    )

    preview = await gmail_service.send_preview(
        db, draft_id, founder_email_id, use_demo_recipient=True
    )

    assert preview.send_allowed is False
    assert preview.recipient == "founder@example.com"
    assert "not a valid email address" in preview.restriction_message


@pytest.mark.asyncio
async def test_compose_history_records_configured_demo_recipient(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    draft_id = uuid.uuid4()
    founder_email_id = uuid.uuid4()
    preview = GmailSendPreview(
        generated_email_id=draft_id,
        founder_id=uuid.uuid4(),
        startup_id=uuid.uuid4(),
        founder_name="Real Founder",
        startup_name="Real Startup",
        recipient="demo@example.com",
        subject="Compose this",
        body="Body",
        demo_mode=True,
        demo_recipient_email="demo@example.com",
        send_allowed=True,
    )
    monkeypatch.setattr(gmail_service, "send_preview", AsyncMock(return_value=preview))
    monkeypatch.setattr(
        gmail_service,
        "_profile",
        AsyncMock(return_value=SimpleNamespace(id=uuid.uuid4())),
    )
    added = []
    def add(row):
        added.append(row)
        row.id = uuid.uuid4()

    db = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: None)),
        add=Mock(side_effect=add),
        commit=AsyncMock(),
        refresh=AsyncMock(side_effect=lambda row: setattr(row, "created_at", datetime.now(timezone.utc))),
    )

    result = await gmail_service.record_compose_opened(
        db, draft_id, founder_email_id, use_demo_recipient=True
    )

    assert result.status == "queued"
    assert added[0].to_email == "demo@example.com"
    assert added[0].founder_email_id == founder_email_id


def _oauth_settings() -> SimpleNamespace:
    return SimpleNamespace(
        GOOGLE_CLIENT_ID="client-id",
        GOOGLE_CLIENT_SECRET="client-secret",
        GOOGLE_OAUTH_REDIRECT_URI="http://localhost:8000/api/gmail/oauth/callback",
        FRONTEND_URL="http://localhost:5173",
        GMAIL_TOKEN_ENCRYPTION_KEY="test-encryption-key",
        GMAIL_OAUTH_STATE_TTL_SECONDS=600,
        OUTREACH_DEMO_MODE=True,
        OUTREACH_DEMO_RECIPIENT_EMAIL="demo@example.com",
    )


@pytest.mark.asyncio
async def test_successful_oauth_persists_encrypted_credentials_and_status(
    db_session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(gmail_service, "get_settings", _oauth_settings)
    profile = UserProfile(full_name="OAuth User", email="oauth@example.com")
    db_session.add(profile)
    await db_session.flush()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)
    state, state_hash = gmail_service._make_state(profile.id, expires_at)
    connection = GmailConnection(
        user_profile_id=profile.id,
        email="pending",
        encrypted_credentials=None,
        oauth_state_hash=state_hash,
        oauth_state_expires_at=expires_at,
    )
    db_session.add(connection)
    await db_session.commit()

    credentials = SimpleNamespace(to_json=lambda: json.dumps({"token": "provider-token"}))
    flow = SimpleNamespace(credentials=credentials, fetch_token=Mock())
    provider = Mock()
    provider.users.return_value.getProfile.return_value.execute.return_value = {
        "emailAddress": "oauth-user@gmail.com"
    }
    monkeypatch.setattr(gmail_service, "_flow", lambda state=None: flow)
    monkeypatch.setattr(gmail_service, "_gmail_service", lambda _: provider)
    monkeypatch.setattr(gmail_service, "_encrypt", lambda value: "fernet-encrypted-credentials")

    email = await gmail_service.complete_authorization(db_session, "authorization-code", state)

    assert email == "oauth-user@gmail.com"
    await db_session.refresh(connection)
    assert connection.email == "oauth-user@gmail.com"
    assert connection.encrypted_credentials == "fernet-encrypted-credentials"
    assert connection.oauth_state_hash is None
    status = await gmail_service.get_status(db_session)
    assert status.connected is True
    assert status.email == "oauth-user@gmail.com"
    assert provider.users.return_value.getProfile.return_value.execute.called


@pytest.mark.asyncio
async def test_failed_oauth_callback_redirects_with_safe_error(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.routes import gmail as gmail_route
    from app.core.exceptions import BadRequestError

    monkeypatch.setattr(
        gmail_route,
        "get_settings",
        lambda: SimpleNamespace(FRONTEND_URL="http://localhost:5173"),
    )
    monkeypatch.setattr(
        gmail_route.gmail_service,
        "complete_authorization",
        AsyncMock(side_effect=BadRequestError("invalid state", details={"error_code": "invalid_oauth_state"})),
    )

    response = await gmail_route.gmail_oauth_callback(
        code="authorization-code", state="oauth-state", error=None, db=object()
    )

    assert response.status_code == 303
    assert "gmail=error" in response.headers["location"]
    assert "reason=invalid_oauth_state" in response.headers["location"]
    assert "authorization-code" not in response.headers["location"]
    assert "oauth-state" not in response.headers["location"]
