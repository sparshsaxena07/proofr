from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from cryptography.fernet import Fernet

from app.schemas.gmail import GmailSendRequest
from app.services import gmail_service


def _settings():
    return SimpleNamespace(
        GOOGLE_CLIENT_ID="client-id",
        GOOGLE_CLIENT_SECRET="client-secret",
        GOOGLE_OAUTH_REDIRECT_URI="http://localhost:8000/api/gmail/oauth/callback",
        FRONTEND_URL="http://localhost:5173",
        GMAIL_TOKEN_ENCRYPTION_KEY=Fernet.generate_key().decode(),
        GMAIL_OAUTH_STATE_TTL_SECONDS=600,
    )


def test_oauth_state_is_bound_to_profile_and_rejects_tampering(monkeypatch):
    settings = _settings()
    monkeypatch.setattr(gmail_service, "get_settings", lambda: settings)
    profile_id = uuid4()
    expires = datetime.now(timezone.utc) + timedelta(minutes=5)
    state, state_hash = gmail_service._make_state(profile_id, expires)
    gmail_service._verify_state(state, profile_id, state_hash, expires)
    with pytest.raises(Exception):
        gmail_service._verify_state(state + "tampered", profile_id, state_hash, expires)


def test_send_requires_explicit_confirmation():
    with pytest.raises(ValueError):
        GmailSendRequest(founder_email_id=uuid4(), confirmed=False)
