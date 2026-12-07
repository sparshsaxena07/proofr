"""Personalized email draft generation and lifecycle routes."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.generated_email import (
    GeneratedEmailEditRequest,
    GeneratedEmailGenerateRequest,
    GeneratedEmailListResponse,
    GeneratedEmailRead,
    GeneratedEmailRegenerateRequest,
)
from app.services import groq_email_service

router = APIRouter(prefix="/api/generated-emails", tags=["Generated Emails"])


@router.get("", response_model=GeneratedEmailListResponse)
async def list_generated_emails(db: AsyncSession = Depends(get_db)) -> GeneratedEmailListResponse:
    return GeneratedEmailListResponse(items=await groq_email_service.list_drafts(db))


@router.post("/generate", response_model=GeneratedEmailRead, status_code=status.HTTP_201_CREATED)
async def generate_generated_email(
    payload: GeneratedEmailGenerateRequest,
    db: AsyncSession = Depends(get_db),
) -> GeneratedEmailRead:
    return await groq_email_service.generate_draft(db, payload)


@router.get("/{draft_id}", response_model=GeneratedEmailRead)
async def get_generated_email(draft_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> GeneratedEmailRead:
    return await groq_email_service.get_draft(db, draft_id)


@router.patch("/{draft_id}", response_model=GeneratedEmailRead)
async def edit_generated_email(
    draft_id: uuid.UUID,
    payload: GeneratedEmailEditRequest,
    db: AsyncSession = Depends(get_db),
) -> GeneratedEmailRead:
    return await groq_email_service.edit_draft(db, draft_id, payload)


@router.post("/{draft_id}/regenerate", response_model=GeneratedEmailRead)
async def regenerate_generated_email(
    draft_id: uuid.UUID,
    payload: GeneratedEmailRegenerateRequest,
    db: AsyncSession = Depends(get_db),
) -> GeneratedEmailRead:
    return await groq_email_service.regenerate_draft(db, draft_id, payload)


@router.post("/{draft_id}/approve", response_model=GeneratedEmailRead)
async def approve_generated_email(
    draft_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> GeneratedEmailRead:
    return await groq_email_service.approve_draft(db, draft_id)
