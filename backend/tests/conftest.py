"""Pytest fixtures for Proofr PostgreSQL database layer and API health tests."""

import os
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings

if "DATABASE_URL" not in os.environ and "TEST_DATABASE_URL" in os.environ:
    os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]

from app.core.database import get_db  # noqa: E402
from app.main import create_app  # noqa: E402


def _get_test_database_url() -> str:
    env_url = os.getenv("TEST_DATABASE_URL")
    if env_url:
        return env_url
    settings = get_settings()
    if settings.TEST_DATABASE_URL:
        return settings.TEST_DATABASE_URL
    return settings.DATABASE_URL


@pytest.fixture(scope="session")
def test_database_url() -> str:
    """Return PostgreSQL 16 URL used for tests."""
    return _get_test_database_url()


@pytest.fixture(scope="session", autouse=True)
def apply_migrations(test_database_url: str) -> None:
    """Apply Alembic migrations to the test database once per test session."""
    alembic_cfg = Config("alembic.ini")
    os.environ["ALEMBIC_DATABASE_URL"] = test_database_url
    command.upgrade(alembic_cfg, "head")


@pytest_asyncio.fixture
async def db_engine(test_database_url: str) -> AsyncIterator[AsyncEngine]:
    """Create a fresh async engine per test function."""
    engine = create_async_engine(test_database_url, pool_pre_ping=True)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture(autouse=True)
async def clean_tables(db_engine: AsyncEngine) -> AsyncIterator[None]:
    """Truncate all seven domain tables before each test."""
    async with db_engine.begin() as conn:
        await conn.execute(
            text(
                "TRUNCATE TABLE outreach, generated_emails, matches, "
                "founder_emails, founders, user_profiles, startups "
                "RESTART IDENTITY CASCADE"
            )
        )
    yield


@pytest_asyncio.fixture
async def db_session(db_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Yield an async SQLAlchemy session bound to the test engine."""
    session_factory = async_sessionmaker(
        bind=db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    async with session_factory() as session:
        yield session


@pytest_asyncio.fixture
async def client(db_engine: AsyncEngine) -> AsyncIterator[AsyncClient]:
    """Yield an AsyncClient wired to the FastAPI app and test DB session."""
    session_factory = async_sessionmaker(
        bind=db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )

    test_app = create_app()

    async def _override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    test_app.dependency_overrides[get_db] = _override_get_db

    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
