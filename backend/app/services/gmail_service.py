"""Gmail OAuth, encrypted credentials, and explicit approved-draft sending."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any
from urllib.parse import urlencode

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.exceptions import AppError, BadRequestError, ConflictError, NotFoundError
from app.models.founder_email import FounderEmail
from app.models.generated_email import GeneratedEmail
from app.models.gmail_connection import GmailConnection
from app.models.outreach import Outreach
from app.models.user_profile import UserProfile
from app.schemas.gmail import GmailSendPreview, GmailSendRead, GmailStatusRead
from app.services.normalization import normalize_email_syntax

GMAIL_SEND_SCOPE = "https://www.googleapis.com/auth/gmail.send"


def _config() -> Any:
    settings = get_settings()
    missing = [
        name
        for name in (
            "GOOGLE_CLIENT_ID",
            "GOOGLE_CLIENT_SECRET",
            "GMAIL_TOKEN_ENCRYPTION_KEY",
        )
        if not getattr(settings, name)
    ]
    if missing:
        raise AppError(
            "Gmail integration is not configured on the backend.",
            status_code=503,
            error_code="gmail_configuration_missing",
            details={"missing": missing},
        )
    return settings


def _demo_recipient_allowed(recipient: str) -> tuple[bool, str | None]:
    settings = get_settings()
    if not settings.OUTREACH_DEMO_MODE:
        return True, None
    configured = (settings.OUTREACH_DEMO_RECIPIENT_EMAIL or "").strip().lower()
    if not configured:
        return False, "Demo mode is enabled. Configure OUTREACH_DEMO_RECIPIENT_EMAIL to the test inbox you control before sending."
    if recipient.strip().lower() != configured:
        return False, f"Demo mode only permits sends to {settings.OUTREACH_DEMO_RECIPIENT_EMAIL}. The founder's address was not changed."
    return True, None


def _fernet():
    try:
        from cryptography.fernet import Fernet, InvalidToken
    except ImportError as exc:
        raise AppError("The cryptography package is not installed on the backend.", status_code=503, error_code="gmail_crypto_missing") from exc
    try:
        return Fernet(_config().GMAIL_TOKEN_ENCRYPTION_KEY.encode())
    except (ValueError, TypeError) as exc:
        raise AppError("GMAIL_TOKEN_ENCRYPTION_KEY is invalid.", status_code=503, error_code="gmail_encryption_key_invalid") from exc


def _encrypt(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def _decrypt(value: str) -> str:
    try:
        return _fernet().decrypt(value.encode()).decode()
    except Exception as exc:
        raise AppError("Stored Gmail credentials could not be decrypted.", status_code=503, error_code="gmail_credentials_unreadable") from exc


def _state_secret() -> bytes:
    settings = _config()
    return hashlib.sha256(settings.GMAIL_TOKEN_ENCRYPTION_KEY.encode()).digest()


def _make_state(profile_id: uuid.UUID, expires_at: datetime) -> tuple[str, str]:
    nonce = secrets.token_urlsafe(32)
    payload = f"{profile_id}:{int(expires_at.timestamp())}:{nonce}"
    signature = hmac.new(_state_secret(), payload.encode(), hashlib.sha256).hexdigest()
    state = base64.urlsafe_b64encode(f"{payload}:{signature}".encode()).decode().rstrip("=")
    return state, hashlib.sha256(state.encode()).hexdigest()


def _verify_state(state: str, profile_id: uuid.UUID, expected_hash: str | None, expires_at: datetime | None) -> None:
    if not expected_hash or not expires_at or expires_at < datetime.now(timezone.utc):
        raise BadRequestError("Gmail OAuth state is missing or expired.", details={"error_code": "invalid_oauth_state"})
    if not hmac.compare_digest(expected_hash, hashlib.sha256(state.encode()).hexdigest()):
        raise BadRequestError("Gmail OAuth state is invalid.", details={"error_code": "invalid_oauth_state"})
    try:
        raw = base64.urlsafe_b64decode(state + "=" * (-len(state) % 4)).decode()
        state_profile, expiry, nonce, signature = raw.split(":", 3)
        payload = f"{state_profile}:{expiry}:{nonce}"
        valid = hmac.compare_digest(signature, hmac.new(_state_secret(), payload.encode(), hashlib.sha256).hexdigest())
        valid = valid and state_profile == str(profile_id) and int(expiry) >= int(datetime.now(timezone.utc).timestamp())
    except (ValueError, UnicodeDecodeError):
        valid = False
    if not valid:
        raise BadRequestError("Gmail OAuth state is invalid.", details={"error_code": "invalid_oauth_state"})


def _flow(*, state: str | None = None):
    try:
        from google_auth_oauthlib.flow import Flow
    except ImportError as exc:
        raise AppError("Google OAuth dependencies are not installed on the backend.", status_code=503, error_code="gmail_sdk_missing") from exc
    settings = _config()
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [settings.GOOGLE_OAUTH_REDIRECT_URI],
            }
        },
        scopes=[GMAIL_SEND_SCOPE],
        state=state,
    )
    flow.redirect_uri = settings.GOOGLE_OAUTH_REDIRECT_URI
    return flow


async def _profile(db: AsyncSession) -> UserProfile:
    profile = (await db.execute(select(UserProfile).order_by(UserProfile.created_at.asc()).limit(1))).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("Create a user profile before connecting Gmail.")
    return profile


async def get_status(db: AsyncSession) -> GmailStatusRead:
    profile = await _profile(db)
    settings = get_settings()
    connection = (await db.execute(select(GmailConnection).where(GmailConnection.user_profile_id == profile.id))).scalar_one_or_none()
    if connection is None or not connection.encrypted_credentials:
        return GmailStatusRead(
            connected=False,
            demo_mode=settings.OUTREACH_DEMO_MODE,
            demo_recipient_email=settings.OUTREACH_DEMO_RECIPIENT_EMAIL,
        )
    return GmailStatusRead(
        connected=True,
        email=connection.email,
        connected_at=connection.connected_at,
        last_refreshed_at=connection.last_refreshed_at,
        demo_mode=settings.OUTREACH_DEMO_MODE,
        demo_recipient_email=settings.OUTREACH_DEMO_RECIPIENT_EMAIL,
    )


async def create_authorization_url(db: AsyncSession) -> str:
    profile = await _profile(db)
    settings = _config()
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=settings.GMAIL_OAUTH_STATE_TTL_SECONDS)
    state, state_hash = _make_state(profile.id, expires_at)
    connection = (await db.execute(select(GmailConnection).where(GmailConnection.user_profile_id == profile.id))).scalar_one_or_none()
    if connection is None:
        connection = GmailConnection(user_profile_id=profile.id, email="pending", encrypted_credentials=None)
        db.add(connection)
    connection.oauth_state_hash = state_hash
    connection.oauth_state_expires_at = expires_at
    await db.commit()
    flow = _flow(state=state)
    authorization_url, _ = flow.authorization_url(access_type="offline", include_granted_scopes="false", prompt="consent")
    return authorization_url


async def complete_authorization(db: AsyncSession, code: str, state: str) -> str:
    profile = await _profile(db)
    connection = (await db.execute(select(GmailConnection).where(GmailConnection.user_profile_id == profile.id))).scalar_one_or_none()
    if connection is None:
        raise BadRequestError("Gmail OAuth session was not found.", details={"error_code": "invalid_oauth_state"})
    _verify_state(state, profile.id, connection.oauth_state_hash, connection.oauth_state_expires_at)
    connection.oauth_state_hash = None
    connection.oauth_state_expires_at = None
    flow = _flow(state=state)
    try:
        flow.fetch_token(code=code)
        credentials = flow.credentials
        service = _gmail_service(credentials)
        email = service.users().getProfile(userId="me").execute().get("emailAddress")
        if not email:
            raise ValueError("Gmail did not return the connected account address")
    except AppError:
        raise
    except Exception as exc:
        raise AppError("Gmail authorization failed.", status_code=502, error_code="gmail_authorization_failed") from exc
    connection.email = email
    connection.encrypted_credentials = _encrypt(credentials.to_json())
    connection.connected_at = datetime.now(timezone.utc)
    await db.commit()
    return email


async def disconnect(db: AsyncSession) -> None:
    profile = await _profile(db)
    connection = (await db.execute(select(GmailConnection).where(GmailConnection.user_profile_id == profile.id))).scalar_one_or_none()
    if connection is not None:
        await db.delete(connection)
        await db.commit()


def _gmail_service(credentials):
    try:
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise AppError("Google API dependencies are not installed on the backend.", status_code=503, error_code="gmail_sdk_missing") from exc
    return build("gmail", "v1", credentials=credentials, cache_discovery=False)


async def _credentials(db: AsyncSession):
    profile = await _profile(db)
    connection = (await db.execute(select(GmailConnection).where(GmailConnection.user_profile_id == profile.id))).scalar_one_or_none()
    if connection is None or not connection.encrypted_credentials:
        raise AppError("Connect a Gmail account before sending.", status_code=409, error_code="gmail_not_connected")
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        credentials = Credentials.from_authorized_user_info(json.loads(_decrypt(connection.encrypted_credentials)), [GMAIL_SEND_SCOPE])
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
            connection.encrypted_credentials = _encrypt(credentials.to_json())
            connection.last_refreshed_at = datetime.now(timezone.utc)
            await db.commit()
        return credentials
    except AppError:
        raise
    except Exception as exc:
        raise AppError("Gmail authorization is no longer valid. Reconnect the account.", status_code=401, error_code="gmail_authorization_revoked") from exc


async def send_preview(
    db: AsyncSession,
    draft_id: uuid.UUID,
    founder_email_id: uuid.UUID,
    *,
    use_demo_recipient: bool = False,
) -> GmailSendPreview:
    draft = (await db.execute(select(GeneratedEmail).options(selectinload(GeneratedEmail.founder), selectinload(GeneratedEmail.startup)).where(GeneratedEmail.id == draft_id))).scalar_one_or_none()
    if draft is None:
        raise NotFoundError("Generated email draft not found.")
    if draft.status != "approved":
        raise BadRequestError("Only approved email drafts can be sent.", details={"error_code": "draft_not_approved"})
    email_record = (await db.execute(select(FounderEmail).where(FounderEmail.id == founder_email_id, FounderEmail.founder_id == draft.founder_id))).scalar_one_or_none()
    if email_record is None:
        raise NotFoundError("The selected founder email was not found.")
    settings = get_settings()
    configured_raw = (settings.OUTREACH_DEMO_RECIPIENT_EMAIL or "").strip()
    configured_email = None
    if configured_raw:
        try:
            configured_email = normalize_email_syntax(configured_raw)
        except ValueError:
            configured_email = None
    recipient = email_record.email
    if use_demo_recipient:
        if not settings.OUTREACH_DEMO_MODE:
            send_allowed = False
            restriction_message = "The configured test inbox can only be selected while demo mode is enabled."
        elif not configured_raw:
            send_allowed = False
            restriction_message = "Demo mode is enabled, but OUTREACH_DEMO_RECIPIENT_EMAIL is not configured."
        elif configured_email is None:
            send_allowed = False
            restriction_message = "OUTREACH_DEMO_RECIPIENT_EMAIL is not a valid email address."
        else:
            recipient = configured_email
            send_allowed = True
            restriction_message = None
    else:
        send_allowed, restriction_message = _demo_recipient_allowed(email_record.email)
    return GmailSendPreview(
        generated_email_id=draft.id,
        founder_id=draft.founder_id,
        startup_id=draft.startup_id,
        founder_name=draft.founder.name,
        startup_name=draft.startup.name,
        recipient=recipient,
        subject=draft.subject,
        body=draft.body,
        demo_mode=settings.OUTREACH_DEMO_MODE,
        demo_recipient_email=configured_email,
        send_allowed=send_allowed,
        restriction_message=restriction_message,
    )


async def record_compose_opened(
    db: AsyncSession,
    draft_id: uuid.UUID,
    founder_email_id: uuid.UUID,
    *,
    use_demo_recipient: bool = False,
) -> GmailSendRead:
    """Record a Gmail compose handoff without requiring OAuth or claiming a send."""
    preview = await send_preview(
        db,
        draft_id,
        founder_email_id,
        use_demo_recipient=use_demo_recipient,
    )
    if not preview.send_allowed:
        raise AppError(
            preview.restriction_message or "This compose handoff is blocked by demo mode.",
            status_code=403,
            error_code="demo_compose_restricted",
        )

    profile = await _profile(db)
    existing = (
        await db.execute(
            select(Outreach).where(Outreach.generated_email_id == draft_id)
        )
    ).scalar_one_or_none()
    if existing is not None:
        if existing.status == "queued":
            return GmailSendRead.model_validate(existing)
        raise ConflictError(
            "This approved draft already has an outreach record.",
            error_code="duplicate_outreach",
        )

    outreach = Outreach(
        user_profile_id=profile.id,
        generated_email_id=draft_id,
        startup_id=preview.startup_id,
        founder_id=preview.founder_id,
        founder_email_id=founder_email_id,
        to_email=preview.recipient,
        subject_snapshot=preview.subject,
        body_snapshot=preview.body,
        status="queued",
    )
    db.add(outreach)
    await db.commit()
    await db.refresh(outreach)
    return GmailSendRead.model_validate(outreach)


async def send_approved_draft(db: AsyncSession, draft_id: uuid.UUID, founder_email_id: uuid.UUID) -> GmailSendRead:
    preview = await send_preview(db, draft_id, founder_email_id)
    if not preview.send_allowed:
        raise AppError(
            preview.restriction_message or "This send is blocked by demo mode.",
            status_code=403,
            error_code="demo_send_restricted",
        )
    profile = await _profile(db)
    existing = (await db.execute(select(Outreach).where(Outreach.generated_email_id == draft_id))).scalar_one_or_none()
    if existing is not None:
        raise ConflictError("This approved draft has already been sent.", error_code="duplicate_send")
    outreach = Outreach(user_profile_id=profile.id, generated_email_id=draft_id, startup_id=preview.startup_id, founder_id=preview.founder_id, founder_email_id=founder_email_id, to_email=preview.recipient, subject_snapshot=preview.subject, body_snapshot=preview.body, status="pending")
    db.add(outreach)
    await db.flush()
    try:
        credentials = await _credentials(db)
        message = EmailMessage()
        message["To"] = preview.recipient
        message["Subject"] = preview.subject
        message.set_content(preview.body)
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode().rstrip("=")
        response = _gmail_service(credentials).users().messages().send(userId="me", body={"raw": raw}).execute()
        outreach.provider_message_id = response.get("id")
        outreach.status = "sent"
        outreach.sent_at = datetime.now(timezone.utc)
        outreach.error_message = None
        await db.commit()
        await db.refresh(outreach)
        return GmailSendRead.model_validate(outreach)
    except AppError:
        outreach.status = "failed"
        outreach.error_message = "Gmail send failed."
        await db.commit()
        raise
    except Exception as exc:
        outreach.status = "failed"
        outreach.error_message = "Gmail send failed."
        await db.commit()
        raise AppError("Gmail could not send this email. No delivery was claimed.", status_code=502, error_code="gmail_send_failed") from exc


async def list_history(db: AsyncSession) -> list[GmailSendRead]:
    profile = await _profile(db)
    rows = (
        await db.execute(
            select(Outreach)
            .options(selectinload(Outreach.founder), selectinload(Outreach.startup))
            .where(Outreach.user_profile_id == profile.id)
            .order_by(Outreach.created_at.desc())
        )
    ).scalars().all()
    return [
        GmailSendRead.model_validate(row).model_copy(
            update={"founder_name": row.founder.name, "startup_name": row.startup.name}
        )
        for row in rows
    ]
