"""Pydantic v2 schemas for startup/founder discovery and matching APIs."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.base import MatchStatus, ResearchStatus
from app.services.normalization import (
    FOUNDER_TRACKED_FIELDS,
    STARTUP_TRACKED_FIELDS,
    compute_completeness_score,
    compute_founder_missing_fields,
    compute_startup_missing_fields,
)


class MatchStartupSummary(BaseModel):
    """Startup context embedded in a match result."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    website: str | None
    normalized_domain: str | None
    industry: str | None
    location: str | None
    batch: str | None
    research_status: ResearchStatus
    completeness_score: float


class MatchFounderSummary(BaseModel):
    """Founder context embedded in a match result."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    designation: str | None
    linkedin_url: str | None
    research_status: ResearchStatus
    completeness_score: float


class MatchRead(BaseModel):
    """Serialized match record with embedded startup, founder, reasons, and breakdown."""

    id: uuid.UUID
    user_profile_id: uuid.UUID
    startup_id: uuid.UUID
    founder_id: uuid.UUID | None
    score: float
    status: MatchStatus
    match_reasons: list[str]
    score_breakdown: dict[str, Any]
    startup: MatchStartupSummary
    founder: MatchFounderSummary | None = None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_orm_record(cls, match: Any) -> "MatchRead":
        """Map Match ORM row plus loaded Startup and Founder into MatchRead."""
        startup = match.startup
        startup_missing = compute_startup_missing_fields(startup)
        startup_completeness = compute_completeness_score(
            len(STARTUP_TRACKED_FIELDS), len(startup_missing)
        )

        founder_summary = None
        if match.founder is not None:
            f = match.founder
            founder_missing = compute_founder_missing_fields(f)
            founder_completeness = compute_completeness_score(
                len(FOUNDER_TRACKED_FIELDS), len(founder_missing)
            )
            founder_summary = MatchFounderSummary(
                id=f.id,
                name=f.name,
                designation=f.designation,
                linkedin_url=f.linkedin_url,
                research_status=ResearchStatus(f.research_status),
                completeness_score=founder_completeness,
            )

        return cls(
            id=match.id,
            user_profile_id=match.user_profile_id,
            startup_id=match.startup_id,
            founder_id=match.founder_id,
            score=float(match.score),
            status=MatchStatus(match.status),
            match_reasons=list(match.match_reasons or []),
            score_breakdown=dict(match.score_breakdown or {}),
            startup=MatchStartupSummary(
                id=startup.id,
                name=startup.name,
                website=startup.website,
                normalized_domain=startup.normalized_domain,
                industry=startup.industry,
                location=startup.location,
                batch=startup.batch,
                research_status=ResearchStatus(startup.research_status),
                completeness_score=startup_completeness,
            ),
            founder=founder_summary,
            created_at=match.created_at,
            updated_at=match.updated_at,
        )


class MatchOverviewStats(BaseModel):
    """Real database overview counts for the discovery header."""

    total_available_startups: int = Field(ge=0)
    total_available_founders: int = Field(ge=0)
    total_generated_matches: int = Field(ge=0)
    highest_match_score: float | None = None
    saved_count: int = Field(ge=0)
    dismissed_count: int = Field(ge=0)


class MatchListResponse(BaseModel):
    """Paginated match list with real discovery overview statistics."""

    items: list[MatchRead]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    limit: int = Field(ge=1)
    pages: int = Field(ge=0)
    summary: MatchOverviewStats


class MatchRunRequest(BaseModel):
    """Optional parameters when running the matching engine."""

    startup_ids: list[uuid.UUID] | None = None


class MatchRunSummary(BaseModel):
    """Execution summary returned by POST /api/matches/run."""

    matches_created: int = Field(ge=0)
    matches_updated: int = Field(ge=0)
    total_matches_evaluated: int = Field(ge=0)
    semantic_used: bool
    semantic_model: str | None = None
    highest_score: float | None = None
    total_startups: int = Field(ge=0)
    total_founders: int = Field(ge=0)


class MatchStatusUpdate(BaseModel):
    """Payload to update a match's workflow status (e.g., saved, dismissed)."""

    status: MatchStatus


SortByOption = Literal["score", "created_at", "updated_at"]
SortOrderOption = Literal["asc", "desc"]
