"""Startup and founder discovery / matching API routes."""

import uuid

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.base import MatchStatus, ResearchStatus
from app.schemas.match import (
    MatchListResponse,
    MatchRead,
    MatchRunRequest,
    MatchRunSummary,
    MatchStatusUpdate,
    SortByOption,
    SortOrderOption,
)
from app.services import match_service

router = APIRouter(prefix="/api/matches", tags=["Matches"])


@router.post(
    "/run",
    response_model=MatchRunSummary,
    summary="Generate or refresh startup and founder matches",
)
async def run_matches(
    payload: MatchRunRequest | None = Body(default=None),
    db: AsyncSession = Depends(get_db),
) -> MatchRunSummary:
    """Evaluate all startups and founders against the saved user profile."""
    return await match_service.run_matches(db, payload)


@router.get(
    "",
    response_model=MatchListResponse,
    summary="List saved matches",
)
async def list_matches(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    industry: str | None = Query(default=None),
    batch: str | None = Query(default=None),
    location: str | None = Query(default=None),
    founder_name: str | None = Query(default=None),
    min_score: float | None = Query(default=None, ge=0, le=100),
    max_score: float | None = Query(default=None, ge=0, le=100),
    research_status: ResearchStatus | None = Query(default=None),
    status: MatchStatus | None = Query(default=None),
    sort_by: SortByOption = Query(default="score"),
    sort_order: SortOrderOption = Query(default="desc"),
    db: AsyncSession = Depends(get_db),
) -> MatchListResponse:
    """Retrieve saved matches with pagination, filters, sorting, and real overview stats."""
    return await match_service.list_matches(
        db,
        page=page,
        limit=limit,
        industry=industry,
        batch=batch,
        location=location,
        founder_name=founder_name,
        min_score=min_score,
        max_score=max_score,
        research_status=research_status,
        status=status,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get(
    "/{match_id}",
    response_model=MatchRead,
    summary="Get match details",
)
async def get_match(
    match_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> MatchRead:
    """Retrieve a specific match and its structured explanation."""
    return await match_service.get_match(db, match_id)


@router.patch(
    "/{match_id}",
    response_model=MatchRead,
    summary="Update match status",
)
async def update_match(
    match_id: uuid.UUID,
    payload: MatchStatusUpdate,
    db: AsyncSession = Depends(get_db),
) -> MatchRead:
    """Update match status (e.g., saved, dismissed, suggested)."""
    return await match_service.update_match_status(db, match_id, payload)
