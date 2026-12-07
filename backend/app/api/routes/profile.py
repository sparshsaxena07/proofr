"""User profile and PDF resume upload/extraction API routes."""

from fastapi import APIRouter, Body, Depends, File, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.profile import (
    ResumeExtractionResponse,
    ResumeExtractRequest,
    ResumeUploadResponse,
    UserProfileCreate,
    UserProfileRead,
    UserProfileUpdate,
)
from app.services import profile_service

router = APIRouter(prefix="/api/profile", tags=["Profile"])


@router.get(
    "",
    response_model=UserProfileRead,
    summary="Get current user profile",
)
async def get_profile(db: AsyncSession = Depends(get_db)) -> UserProfileRead:
    """Retrieve the current user's saved professional profile."""
    return await profile_service.get_profile(db)


@router.post(
    "",
    response_model=UserProfileRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create user profile",
)
async def create_profile(
    payload: UserProfileCreate,
    db: AsyncSession = Depends(get_db),
) -> UserProfileRead:
    """Create the user profile if one does not exist."""
    return await profile_service.create_profile(db, payload)


@router.patch(
    "",
    response_model=UserProfileRead,
    summary="Update user profile",
)
async def update_profile(
    payload: UserProfileUpdate,
    db: AsyncSession = Depends(get_db),
) -> UserProfileRead:
    """Update confirmed user profile fields."""
    return await profile_service.update_profile(db, payload)


@router.post(
    "/resume",
    response_model=ResumeUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload PDF resume",
)
async def upload_resume(
    file: UploadFile = File(..., description="PDF resume (max 5 MB)"),
    db: AsyncSession = Depends(get_db),
) -> ResumeUploadResponse:
    """Validate and safely store an uploaded PDF resume outside static directories."""
    return await profile_service.upload_resume(db, file)


@router.post(
    "/resume/extract",
    response_model=ResumeExtractionResponse,
    summary="Extract structured information from uploaded PDF resume",
)
async def extract_resume(
    payload: ResumeExtractRequest | None = Body(default=None),
    db: AsyncSession = Depends(get_db),
) -> ResumeExtractionResponse:
    """Extract best-effort structured fields from the stored PDF without overwriting saved profile data."""
    stored_filename = payload.stored_filename if payload else None
    return await profile_service.extract_resume(db, stored_filename=stored_filename)
