"""Environment-driven application configuration."""

from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "Proofr API"
    APP_VERSION: str = "0.1.0"
    APP_ENV: str = "development"
    DEBUG: bool = False

    DATABASE_URL: str = Field(
        ...,
        description="Async PostgreSQL connection string (postgresql+asyncpg://...)",
    )
    TEST_DATABASE_URL: str | None = Field(
        default=None,
        description="Optional async PostgreSQL connection string for tests",
    )

    DB_POOL_SIZE: int = Field(default=10, ge=1, le=100)
    DB_MAX_OVERFLOW: int = Field(default=20, ge=0, le=100)
    DB_ECHO: bool = False

    CORS_ORIGINS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://localhost:3000"]
    )

    RESUME_UPLOAD_DIR: str = "storage/resumes"
    MAX_RESUME_SIZE_BYTES: int = Field(default=5 * 1024 * 1024, ge=1024)

    ENABLE_SEMANTIC_MATCHING: bool = True
    SEMANTIC_MODEL_NAME: str = "all-MiniLM-L6-v2"

    GROQ_API_KEY: str | None = None
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    GROQ_MAX_OUTPUT_TOKENS: int = Field(default=700, ge=100, le=2000)

    GOOGLE_CLIENT_ID: str | None = None
    GOOGLE_CLIENT_SECRET: str | None = None
    GOOGLE_OAUTH_REDIRECT_URI: str = "http://localhost:8000/api/gmail/oauth/callback"
    FRONTEND_URL: str = "http://localhost:5173"
    GMAIL_TOKEN_ENCRYPTION_KEY: str | None = None
    GMAIL_OAUTH_STATE_TTL_SECONDS: int = Field(default=600, ge=60, le=1800)

    # Safety default: real-founder sends remain disabled unless explicitly turned off.
    OUTREACH_DEMO_MODE: bool = True
    OUTREACH_DEMO_RECIPIENT_EMAIL: str | None = None

    @field_validator("GROQ_MODEL")
    @classmethod
    def validate_groq_model(cls, value: str) -> str:
        allowed = {"openai/gpt-oss-120b"}
        if value not in allowed:
            raise ValueError(
                "Unsupported GROQ_MODEL. Only the approved Free-plan model is allowed: "
                "openai/gpt-oss-120b."
            )
        return value

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        """Parse comma-separated or list CORS origins."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return [origin.strip() for origin in value if origin.strip()]

    @field_validator("DATABASE_URL", "TEST_DATABASE_URL")
    @classmethod
    def validate_asyncpg_scheme(cls, value: str | None) -> str | None:
        """Ensure PostgreSQL URLs use the asyncpg driver."""
        if value is None:
            return None
        if not value.startswith("postgresql+asyncpg://"):
            raise ValueError(
                "PostgreSQL URL must use the 'postgresql+asyncpg://' scheme."
            )
        return value


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
