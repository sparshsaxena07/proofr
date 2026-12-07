"""Startup management and CSV import API routes."""

import uuid

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import BadRequestError
from app.models.base import ResearchStatus
from app.schemas.common import PaginatedResponse
from app.schemas.csv_import import CsvImportSummary
from app.schemas.startup import (
    StartupCreate,
    StartupDetailRead,
    StartupRead,
    StartupUpdate,
)
from app.services import csv_import_service, startup_service

router = APIRouter(prefix="/api/startups", tags=["Startups"])


@router.get(
    "",
    response_model=PaginatedResponse[StartupRead],
    summary="List startups",
)
async def list_startups(
    page: int = Query(default=1, ge=1, description="1-based page number"),
    limit: int = Query(default=20, ge=1, le=100, description="Items per page"),
    search: str | None = Query(default=None, description="Search by startup name"),
    industry: str | None = Query(default=None, description="Filter by industry"),
    location: str | None = Query(default=None, description="Filter by location"),
    batch: str | None = Query(
        default=None, description="Filter by accelerator batch"
    ),
    research_status: ResearchStatus | None = Query(
        default=None, description="Filter by research status"
    ),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[StartupRead]:
    """List startups with pagination, name search, and metadata filters."""
    return await startup_service.list_startups(
        db,
        page=page,
        limit=limit,
        search=search,
        industry=industry,
        location=location,
        batch=batch,
        research_status=research_status,
    )


@router.post(
    "/import",
    response_model=CsvImportSummary,
    summary="Import startups and founders from CSV",
)
async def import_startups(
    file: UploadFile = File(..., description="UTF-8 CSV file containing startup and founder rows"),
    db: AsyncSession = Depends(get_db),
) -> CsvImportSummary:
    """Import startups, founders, and optional emails idempotently using row-level savepoints."""
    if file.filename and not file.filename.lower().endswith(".csv"):
        raise BadRequestError("Uploaded file must have a .csv extension.")

    content = await file.read()
    return await csv_import_service.import_startups_csv(db, content)


@router.get(
    "/{startup_id}",
    response_model=StartupDetailRead,
    summary="Get startup details",
)
async def get_startup(
    startup_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> StartupDetailRead:
    """Retrieve complete startup details along with associated founders."""
    return await startup_service.get_startup(db, startup_id)


@router.post(
    "",
    response_model=StartupRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a startup",
)
async def create_startup(
    payload: StartupCreate,
    db: AsyncSession = Depends(get_db),
) -> StartupRead:
    """Create a startup record while preventing duplicate names or domains."""
    return await startup_service.create_startup(db, payload)


@router.patch(
    "/{startup_id}",
    response_model=StartupRead,
    summary="Update a startup",
)
async def update_startup(
    startup_id: uuid.UUID,
    payload: StartupUpdate,
    db: AsyncSession = Depends(get_db),
) -> StartupRead:
    """Partially update permitted startup fields and recalculate normalized values."""
    return await startup_service.update_startup(db, startup_id, payload)


@router.delete(
    "/{startup_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a startup",
)
async def delete_startup(
    startup_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Safely delete a startup unless outreach history references it (returns 409)."""
    await startup_service.delete_startup(db, startup_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
