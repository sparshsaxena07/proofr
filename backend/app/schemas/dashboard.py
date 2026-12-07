"""Pydantic v2 schemas for the research dashboard summary endpoint."""

from pydantic import BaseModel, Field


class MissingDataSummary(BaseModel):
    """Counts of missing key enrichment fields across startups and founders."""

    startups_missing_website: int = Field(ge=0)
    startups_missing_linkedin: int = Field(ge=0)
    startups_missing_description: int = Field(ge=0)
    founders_missing_linkedin: int = Field(ge=0)
    founders_missing_designation: int = Field(ge=0)
    founders_without_emails: int = Field(ge=0)


class DashboardSummaryResponse(BaseModel):
    """Operational metrics for startup/founder research and email verification."""

    total_startups: int = Field(ge=0)
    total_founders: int = Field(ge=0)
    total_founder_emails: int = Field(ge=0)

    startups_pending_research: int = Field(ge=0)
    startups_in_progress: int = Field(ge=0)
    startups_completed: int = Field(ge=0)
    startups_needs_review: int = Field(ge=0)

    founders_pending_research: int = Field(ge=0)
    founders_in_progress: int = Field(ge=0)
    founders_completed: int = Field(ge=0)
    founders_needs_review: int = Field(ge=0)

    emails_verified: int = Field(ge=0)
    emails_unverified: int = Field(ge=0)
    emails_domain_mx_checked: int = Field(ge=0)

    records_needing_review: int = Field(ge=0)
    research_completion_rate: float = Field(ge=0.0, le=100.0)
    missing_data_summary: MissingDataSummary
