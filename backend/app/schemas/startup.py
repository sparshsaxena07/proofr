"""Pydantic v2 schemas for startups."""

import uuid
from datetime import datetime

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
    field_validator,
)

from app.models.base import ResearchStatus
from app.schemas.founder import FounderRead
from app.services.normalization import (
    STARTUP_TRACKED_FIELDS,
    clean_optional_str,
    compute_completeness_score,
    compute_startup_missing_fields,
    normalize_linkedin_url,
)


class StartupBase(BaseModel):
    """Shared validated startup fields."""

    name: str = Field(..., min_length=1, max_length=255)
    website: AnyHttpUrl | None = None
    company_linkedin_url: AnyHttpUrl | None = None
    industry: str | None = Field(default=None, max_length=150)
    description: str | None = None
    location: str | None = Field(default=None, max_length=150)
    batch: str | None = Field(default=None, max_length=100)
    source_urls: list[AnyHttpUrl] = Field(default_factory=list)
    research_status: ResearchStatus = ResearchStatus.PENDING

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = clean_optional_str(value)
        if not cleaned:
            raise ValueError("Startup name cannot be blank.")
        return cleaned

    @field_validator("industry", "description", "location", "batch")
    @classmethod
    def clean_text_fields(cls, value: str | None) -> str | None:
        return clean_optional_str(value)

    @field_validator("company_linkedin_url")
    @classmethod
    def validate_company_linkedin(
        cls, value: AnyHttpUrl | None
    ) -> AnyHttpUrl | None:
        if value is None:
            return None
        normalize_linkedin_url(str(value))
        return value


class StartupCreate(StartupBase):
    """Payload to create a startup."""


class StartupUpdate(BaseModel):
    """Payload to enrich or partially update a startup."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    website: AnyHttpUrl | None = None
    company_linkedin_url: AnyHttpUrl | None = None
    industry: str | None = Field(default=None, max_length=150)
    description: str | None = None
    location: str | None = Field(default=None, max_length=150)
    batch: str | None = Field(default=None, max_length=100)
    source_urls: list[AnyHttpUrl] | None = None
    research_status: ResearchStatus | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = clean_optional_str(value)
        if not cleaned:
            raise ValueError("Startup name cannot be blank.")
        return cleaned

    @field_validator("industry", "description", "location", "batch")
    @classmethod
    def clean_text_fields(cls, value: str | None) -> str | None:
        return clean_optional_str(value)

    @field_validator("company_linkedin_url")
    @classmethod
    def validate_company_linkedin(
        cls, value: AnyHttpUrl | None
    ) -> AnyHttpUrl | None:
        if value is None:
            return None
        normalize_linkedin_url(str(value))
        return value


class StartupRead(BaseModel):
    """Standard startup response schema with missing-field reporting."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    normalized_name: str
    website: str | None
    normalized_domain: str | None
    company_linkedin_url: str | None
    normalized_company_linkedin_url: str | None
    industry: str | None
    description: str | None
    location: str | None
    batch: str | None
    source_urls: list[str]
    research_status: ResearchStatus
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def missing_fields(self) -> list[str]:
        """Tracked startup enrichment fields not yet populated."""
        return compute_startup_missing_fields(self)

    @computed_field
    @property
    def completeness_score(self) -> float:
        """Percentage of tracked startup enrichment fields populated."""
        return compute_completeness_score(
            len(STARTUP_TRACKED_FIELDS), len(self.missing_fields)
        )


class StartupDetailRead(StartupRead):
    """Complete startup details including associated founders."""

    founders: list[FounderRead] = Field(default_factory=list)
