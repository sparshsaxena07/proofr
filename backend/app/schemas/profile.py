"""Pydantic v2 schemas for user profile, resume upload, and resume extraction."""

import uuid
from datetime import datetime

from typing import Literal

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from app.services.normalization import clean_optional_str, normalize_linkedin_url


ConfidenceLevel = Literal["high", "medium", "low"]


def _clean_nullable_entry_str(value: object) -> str | None:
    if value is None:
        return None
    cleaned = clean_optional_str(str(value))
    return cleaned or None


class EducationEntry(BaseModel):
    """Structured education item for user profile and resume extraction."""

    institution: str = ""
    degree: str = ""
    graduation_year: str = ""
    confidence: ConfidenceLevel | None = None
    needs_review: bool = False


class ExperienceEntry(BaseModel):
    """Structured work experience item for user profile and resume extraction."""

    company: str | None = None
    designation: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    duration: str | None = None
    description: str | None = None
    location: str | None = None
    employment_type: str | None = None
    confidence: ConfidenceLevel | None = None
    needs_review: bool = False

    @model_validator(mode="before")
    @classmethod
    def _normalize_legacy_fields(cls, data: object) -> object:
        if not isinstance(data, dict):
            return data
        normalized = dict(data)
        if not clean_optional_str(normalized.get("designation")) and clean_optional_str(
            normalized.get("role")
        ):
            normalized["designation"] = normalized.get("role")
        for key in (
            "company",
            "designation",
            "start_date",
            "end_date",
            "duration",
            "description",
            "location",
            "employment_type",
        ):
            if key in normalized:
                normalized[key] = _clean_nullable_entry_str(normalized[key])
        if not normalized.get("duration"):
            start = normalized.get("start_date")
            end = normalized.get("end_date")
            if start and end:
                normalized["duration"] = f"{start} - {end}"
            elif start:
                normalized["duration"] = start
        return normalized


class ResponsibilityEntry(BaseModel):
    """Structured leadership responsibility kept separate from employment."""

    role: str | None = None
    organization: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    duration: str | None = None
    description: str | None = None
    confidence: ConfidenceLevel | None = None
    needs_review: bool = False


class ProjectEntry(BaseModel):
    """Structured project item for user profile and resume extraction."""

    title: str | None = None
    name: str | None = None
    project_url: str | None = None
    url: str | None = None
    technologies: list[str] = Field(default_factory=list)
    description: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    confidence: ConfidenceLevel | None = None
    needs_review: bool = False

    @model_validator(mode="before")
    @classmethod
    def _normalize_legacy_fields(cls, data: object) -> object:
        if not isinstance(data, dict):
            return data
        normalized = dict(data)
        if not clean_optional_str(normalized.get("title")) and clean_optional_str(
            normalized.get("name")
        ):
            normalized["title"] = normalized.get("name")
        if not clean_optional_str(normalized.get("name")) and clean_optional_str(
            normalized.get("title")
        ):
            normalized["name"] = normalized.get("title")
        if not clean_optional_str(normalized.get("project_url")) and clean_optional_str(
            normalized.get("url")
        ):
            normalized["project_url"] = normalized.get("url")
        if not clean_optional_str(normalized.get("url")) and clean_optional_str(
            normalized.get("project_url")
        ):
            normalized["url"] = normalized.get("project_url")
        for key in ("title", "project_url", "description", "start_date", "end_date"):
            if key in normalized:
                normalized[key] = _clean_nullable_entry_str(normalized[key])
        return normalized


class UserProfileBase(BaseModel):
    """Shared validated fields for user profile create and read."""

    full_name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=40)
    headline: str | None = Field(default=None, max_length=300)
    bio: str | None = None
    education: list[EducationEntry] = Field(default_factory=list)
    experience: list[ExperienceEntry] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    projects: list[ProjectEntry] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)
    career_goals: str | None = None
    target_industries: list[str] = Field(default_factory=list)
    target_locations: list[str] = Field(default_factory=list)
    target_roles: list[str] = Field(default_factory=list)
    portfolio_url: AnyHttpUrl | None = None
    linkedin_url: AnyHttpUrl | None = None
    github_url: AnyHttpUrl | None = None
    leetcode_url: AnyHttpUrl | None = None
    codeforces_url: AnyHttpUrl | None = None
    other_links: list[AnyHttpUrl] = Field(default_factory=list)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        cleaned = clean_optional_str(value)
        if not cleaned:
            raise ValueError("Full name cannot be blank.")
        return cleaned

    @field_validator("phone", "headline", "bio", "career_goals")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        return clean_optional_str(value)

    @field_validator("linkedin_url")
    @classmethod
    def validate_linkedin(cls, value: AnyHttpUrl | None) -> AnyHttpUrl | None:
        if value is None:
            return None
        normalize_linkedin_url(str(value))
        return value


class UserProfileCreate(UserProfileBase):
    """Payload to create the user profile."""

    resume_stored_filename: str | None = Field(default=None, max_length=255)
    resume_original_filename: str | None = Field(default=None, max_length=255)


class UserProfileUpdate(BaseModel):
    """Payload to partially or fully update the user profile."""

    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    headline: str | None = Field(default=None, max_length=300)
    bio: str | None = None
    education: list[EducationEntry] | None = None
    experience: list[ExperienceEntry] | None = None
    skills: list[str] | None = None
    projects: list[ProjectEntry] | None = None
    certifications: list[str] | None = None
    interests: list[str] | None = None
    career_goals: str | None = None
    target_industries: list[str] | None = None
    target_locations: list[str] | None = None
    target_roles: list[str] | None = None
    portfolio_url: AnyHttpUrl | None = None
    linkedin_url: AnyHttpUrl | None = None
    github_url: AnyHttpUrl | None = None
    leetcode_url: AnyHttpUrl | None = None
    codeforces_url: AnyHttpUrl | None = None
    other_links: list[AnyHttpUrl] | None = None
    resume_stored_filename: str | None = Field(default=None, max_length=255)
    resume_original_filename: str | None = Field(default=None, max_length=255)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = clean_optional_str(value)
        if not cleaned:
            raise ValueError("Full name cannot be blank.")
        return cleaned

    @field_validator("phone", "headline", "bio", "career_goals")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        return clean_optional_str(value)

    @field_validator("linkedin_url")
    @classmethod
    def validate_linkedin(cls, value: AnyHttpUrl | None) -> AnyHttpUrl | None:
        if value is None:
            return None
        normalize_linkedin_url(str(value))
        return value


class ResumeMetadataRead(BaseModel):
    """Public resume metadata (never exposes local filesystem paths)."""

    original_filename: str | None = None
    stored_filename: str | None = None
    content_type: str | None = None
    size_bytes: int | None = None
    uploaded_at: datetime | None = None


class UserProfileRead(BaseModel):
    """Saved user profile response schema."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: str
    phone: str | None
    headline: str | None
    bio: str | None
    education: list[EducationEntry]
    experience: list[ExperienceEntry]
    skills: list[str]
    projects: list[ProjectEntry]
    certifications: list[str]
    interests: list[str]
    career_goals: str | None
    target_industries: list[str]
    target_locations: list[str]
    target_roles: list[str]
    portfolio_url: str | None
    linkedin_url: str | None
    github_url: str | None
    leetcode_url: str | None
    codeforces_url: str | None
    other_links: list[str]
    resume: ResumeMetadataRead
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_orm_record(cls, record: object) -> "UserProfileRead":
        """Build UserProfileRead while keeping resume metadata neatly grouped."""
        return cls(
            id=record.id,
            full_name=record.full_name,
            email=record.email,
            phone=record.phone,
            headline=record.headline,
            bio=record.bio,
            education=[EducationEntry(**e) for e in (record.education or [])],
            experience=[ExperienceEntry(**e) for e in (record.experience or [])],
            skills=list(record.skills or []),
            projects=[ProjectEntry(**p) for p in (record.projects or [])],
            certifications=list(record.certifications or []),
            interests=list(record.interests or []),
            career_goals=record.career_goals,
            target_industries=list(record.target_industries or []),
            target_locations=list(record.target_locations or []),
            target_roles=list(record.target_roles or []),
            portfolio_url=record.portfolio_url,
            linkedin_url=record.linkedin_url,
            github_url=record.github_url,
            leetcode_url=record.leetcode_url,
            codeforces_url=record.codeforces_url,
            other_links=list(record.other_links or []),
            resume=ResumeMetadataRead(
                original_filename=record.resume_original_filename,
                stored_filename=record.resume_stored_filename,
                content_type=record.resume_content_type,
                size_bytes=record.resume_size_bytes,
                uploaded_at=record.resume_uploaded_at,
            ),
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class ResumeUploadResponse(BaseModel):
    """Response returned after safely storing an uploaded PDF resume."""

    original_filename: str
    stored_filename: str
    content_type: str
    size_bytes: int
    page_count: int
    uploaded_at: datetime


class ResumeExtractRequest(BaseModel):
    """Optional request body specifying which stored resume file to extract."""

    stored_filename: str | None = Field(default=None, max_length=255)


class ResumeExtractionResponse(BaseModel):
    """Best-effort structured data extracted locally from an uploaded PDF resume."""

    stored_filename: str
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    linkedin_url: str | None = None
    portfolio_url: str | None = None
    github_url: str | None = None
    leetcode_url: str | None = None
    codeforces_url: str | None = None
    other_links: list[str] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    university: str | None = None
    degree: str | None = None
    graduation_year: str | None = None
    experience: list[ExperienceEntry] = Field(default_factory=list)
    positions_of_responsibility: list[ResponsibilityEntry] = Field(default_factory=list)
    previous_companies: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    projects: list[ProjectEntry] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    confidence: dict[str, ConfidenceLevel] = Field(default_factory=dict)
    extraction_notes: list[str] = Field(default_factory=list)
