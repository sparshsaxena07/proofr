"""Founder management and email API routes."""

import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.base import ResearchStatus
from app.schemas.common import PaginatedResponse
from app.schemas.founder import (
    FounderCreate,
    FounderDetailRead,
    FounderEmailCreate,
    FounderEmailRead,
    FounderEmailUpdate,
    FounderRead,
    FounderUpdate,
)
from app.services import founder_service

router = APIRouter(prefix="/api/founders", tags=["Founders"])


@router.get(
    "",
    response_model=PaginatedResponse[FounderRead],
    summary="List founders",
)
async def list_founders(
    page: int = Query(default=1, ge=1, description="1-based page number"),
    limit: int = Query(default=20, ge=1, le=100, description="Items per page"),
    search: str | None = Query(default=None, description="Search by founder name"),
    startup_id: uuid.UUID | None = Query(
        default=None, description="Filter by startup UUID"
    ),
    designation: str | None = Query(
        default=None, description="Filter by founder designation"
    ),
    research_status: ResearchStatus | None = Query(
        default=None, description="Filter by research status"
    ),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[FounderRead]:
    """List founders with pagination, name search, and optional filters."""
    return await founder_service.list_founders(
        db,
        page=page,
        limit=limit,
        search=search,
        startup_id=startup_id,
        designation=designation,
        research_status=research_status,
    )


@router.get(
    "/{founder_id}",
    response_model=FounderDetailRead,
    summary="Get founder details",
)
async def get_founder(
    founder_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> FounderDetailRead:
    """Retrieve complete founder details including startup summary and email records."""
    return await founder_service.get_founder(db, founder_id)


@router.post(
    "",
    response_model=FounderDetailRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a founder",
)
async def create_founder(
    payload: FounderCreate,
    db: AsyncSession = Depends(get_db),
) -> FounderDetailRead:
    """Create a founder linked to an existing startup while preventing duplicates."""
    return await founder_service.create_founder(db, payload)


@router.patch(
    "/{founder_id}",
    response_model=FounderRead,
    summary="Update or enrich a founder",
)
async def update_founder(
    founder_id: uuid.UUID,
    payload: FounderUpdate,
    db: AsyncSession = Depends(get_db),
) -> FounderRead:
    """Enrich or update founder fields and research status."""
    return await founder_service.update_founder(db, founder_id, payload)


@router.delete(
    "/{founder_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a founder",
)
async def delete_founder(
    founder_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Safely delete a founder unless outreach history references them (returns 409)."""
    await founder_service.delete_founder(db, founder_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{founder_id}/emails",
    response_model=list[FounderEmailRead],
    summary="List founder email records",
)
async def list_founder_emails(
    founder_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> list[FounderEmailRead]:
    """Return email records associated with a founder, separating discovery and verification."""
    return await founder_service.list_founder_emails(db, founder_id)


@router.post(
    "/{founder_id}/emails",
    response_model=FounderEmailRead,
    status_code=status.HTTP_201_CREATED,
    summary="Manually add a founder email",
)
async def add_founder_email(
    founder_id: uuid.UUID,
    payload: FounderEmailCreate,
    db: AsyncSession = Depends(get_db),
) -> FounderEmailRead:
    """Manually add an email address for a founder with discovery and verification metadata."""
    return await founder_service.add_founder_email(db, founder_id, payload)


@router.patch(
    "/{founder_id}/emails/{email_id}",
    response_model=FounderEmailRead,
    summary="Update founder email verification status",
)
async def update_founder_email(
    founder_id: uuid.UUID,
    email_id: uuid.UUID,
    payload: FounderEmailUpdate,
    db: AsyncSession = Depends(get_db),
) -> FounderEmailRead:
    """Update MX check or mailbox verification metadata for a founder email."""
    return await founder_service.update_founder_email(db, founder_id, email_id, payload)
