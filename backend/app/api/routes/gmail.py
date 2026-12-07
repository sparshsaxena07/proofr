"""Gmail connection, approved-draft sending, and outreach history routes."""

import logging
import uuid
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.schemas.gmail import (
    GmailComposeRequest,
    GmailConnectRead,
    GmailSendPreview,
    GmailSendRead,
    GmailSendRequest,
    GmailStatusRead,
)
from app.services import gmail_service

router = APIRouter(prefix="/api/gmail", tags=["Gmail"])
logger = logging.getLogger(__name__)


@router.get("/status", response_model=GmailStatusRead)
async def gmail_status(db: AsyncSession = Depends(get_db)) -> GmailStatusRead:
    return await gmail_service.get_status(db)


@router.get("/connect", response_model=GmailConnectRead)
async def connect_gmail(db: AsyncSession = Depends(get_db)) -> GmailConnectRead:
    return GmailConnectRead(authorization_url=await gmail_service.create_authorization_url(db))


@router.get("/oauth/callback")
async def gmail_oauth_callback(
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> RedirectResponse:
    settings = get_settings()
    if error or not code or not state:
        logger.warning("Gmail OAuth was not completed: provider_denied=%s", bool(error))
        query = urlencode({"gmail": "error", "reason": "authorization_denied"})
        return RedirectResponse(f"{settings.FRONTEND_URL}?{query}", status_code=status.HTTP_303_SEE_OTHER)
    try:
        await gmail_service.complete_authorization(db, code, state)
    except Exception as exc:
        # Log only the exception class and safe domain error code. Never log code, state,
        # tokens, client secrets, or credentials.
        details = getattr(exc, "details", None)
        error_code = (
            details.get("error_code") if isinstance(details, dict) else None
        ) or getattr(exc, "error_code", None) or "unexpected_error"
        logger.error(
            "Gmail OAuth callback failed: error_type=%s error_code=%s",
            type(exc).__name__,
            error_code,
        )
        reason = "invalid_oauth_state" if error_code == "invalid_oauth_state" else "authorization_failed"
        query = urlencode({"gmail": "error", "reason": reason})
    else:
        logger.info("Gmail OAuth callback completed and credentials were persisted")
        query = urlencode({"gmail": "connected"})
    return RedirectResponse(f"{settings.FRONTEND_URL}?{query}", status_code=status.HTTP_303_SEE_OTHER)


@router.delete("/connection", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_gmail(db: AsyncSession = Depends(get_db)) -> None:
    await gmail_service.disconnect(db)


@router.get("/send-preview/{draft_id}", response_model=GmailSendPreview)
async def get_send_preview(
    draft_id: uuid.UUID,
    founder_email_id: uuid.UUID,
    use_demo_recipient: bool = Query(default=False),
    db: AsyncSession = Depends(get_db),
) -> GmailSendPreview:
    return await gmail_service.send_preview(
        db, draft_id, founder_email_id, use_demo_recipient=use_demo_recipient
    )


@router.post("/send/{draft_id}", response_model=GmailSendRead, status_code=status.HTTP_201_CREATED)
async def send_approved_email(
    draft_id: uuid.UUID,
    payload: GmailSendRequest,
    db: AsyncSession = Depends(get_db),
) -> GmailSendRead:
    return await gmail_service.send_approved_draft(db, draft_id, payload.founder_email_id)


@router.post("/compose-opened/{draft_id}", response_model=GmailSendRead, status_code=status.HTTP_201_CREATED)
async def record_gmail_compose_opened(
    draft_id: uuid.UUID,
    payload: GmailComposeRequest,
    db: AsyncSession = Depends(get_db),
) -> GmailSendRead:
    """Record that the user opened an approved draft in Gmail compose."""
    return await gmail_service.record_compose_opened(
        db,
        draft_id,
        payload.founder_email_id,
        use_demo_recipient=payload.use_demo_recipient,
    )


@router.get("/history", response_model=list[GmailSendRead])
async def gmail_history(db: AsyncSession = Depends(get_db)) -> list[GmailSendRead]:
    return await gmail_service.list_history(db)
