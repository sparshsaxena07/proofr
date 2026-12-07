"""Database connectivity, health endpoint, and CORS tests."""

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.database import get_db
from app.main import create_app


@pytest.mark.asyncio
async def test_async_sqlalchemy_connectivity(db_engine: AsyncEngine) -> None:
    """Verify async SQLAlchemy + asyncpg executes queries against PostgreSQL 16."""
    async with db_engine.connect() as conn:
        result = await conn.execute(text("SELECT 1"))
        assert result.scalar_one() == 1


@pytest.mark.asyncio
async def test_health_endpoint_connected(client: AsyncClient) -> None:
    """GET /health returns 200 and reports connected PostgreSQL status."""
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
    assert data["app"] == "Proofr API"


@pytest.mark.asyncio
async def test_health_endpoint_disconnected_returns_503() -> None:
    """GET /health returns 503 when PostgreSQL connectivity fails."""

    class _FailingSession:
        async def execute(self, *_args: object, **_kwargs: object) -> None:
            raise ConnectionError("Simulated PostgreSQL outage")

    test_app = create_app()

    async def _broken_db():
        yield _FailingSession()

    test_app.dependency_overrides[get_db] = _broken_db
    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        response = await ac.get("/health")

    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "degraded"
    assert data["database"] == "disconnected"


@pytest.mark.asyncio
async def test_cors_preflight_allows_vite_origin(client: AsyncClient) -> None:
    """Verify CORS headers allow the React + Vite frontend origin."""
    response = await client.options(
        "/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
