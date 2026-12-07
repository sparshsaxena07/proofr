"""Health endpoint Pydantic schema."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check payload reporting API and PostgreSQL status."""

    status: str
    database: str
    app: str
    version: str
