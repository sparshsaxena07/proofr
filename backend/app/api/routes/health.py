"""Health check route verifying live PostgreSQL connectivity."""

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import check_db_connection, get_db
from app.schemas.health import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(
    db: AsyncSession = Depends(get_db),
) -> HealthResponse | JSONResponse:
    """Run a live SELECT 1 against PostgreSQL and return connectivity status."""
    settings = get_settings()
    try:
        await check_db_connection(db)
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "degraded",
                "database": "disconnected",
                "app": settings.APP_NAME,
                "version": settings.APP_VERSION,
            },
        )

    return HealthResponse(
        status="ok",
        database="connected",
        app=settings.APP_NAME,
        version=settings.APP_VERSION,
    )
