"""FastAPI application factory, CORS configuration, and lifecycle hooks."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import dashboard, founders, generated_emails, gmail, health, matches, profile, startups
from app.core.config import get_settings
from app.core.database import dispose_engine, get_engine
from app.core.exceptions import register_exception_handlers


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Initialize async database engine on startup and dispose on shutdown."""
    get_engine()
    try:
        yield
    finally:
        await dispose_engine()


def create_app() -> FastAPI:
    """Create and configure the Proofr FastAPI application."""
    settings = get_settings()

    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(application)
    application.include_router(health.router)
    application.include_router(dashboard.router)
    application.include_router(profile.router)
    application.include_router(generated_emails.router)
    application.include_router(gmail.router)
    application.include_router(matches.router)
    application.include_router(startups.router)
    application.include_router(founders.router)

    return application


app = create_app()
