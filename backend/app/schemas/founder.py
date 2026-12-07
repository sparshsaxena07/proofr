"""Pydantic v2 schemas for founders and founder email records."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    computed_field,
    field_validator,
    model_validator,
)

from app.models.base import EmailVerificationStatus, ResearchStatus
from app.services.normalization import (
    FOUNDER_TRACKED_FIELDS,
    clean_optional_str,
    compute_completeness_score,
    compute_founder_missing_fields,
    normalize_linkedin_url,
)


def _enforce_mx_not_mailbox_proof(
    verification_status: EmailVerificationStatus | None,
    mailbox_verified: bool | None,
) -> None:
    if (
        verification_status == EmailVerificationStatus.DOMAIN_MX_VALID
        and mailbox_verified is True
    ):
        raise ValueError(
            "DNS/MX validation does not prove mailbox existence; mailbox_verified cannot be true when verification_status is domain_mx_valid."
        )


class EmailDiscoveryMetadata(BaseModel):
    """Email discovery provenance kept separate from verification status."""

    method: str | None = None
    source_url: str | None = None
    confidence_score: float | None = Field(default=None, ge=0.0, le=1.0)
    discovered_at: datetime | None = None


class EmailVerificationMetadata(BaseModel):
    """Email verification status; DNS/MX never implies mailbox existence."""

    status: EmailVerificationStatus
    domain_mx_checked: bool
    has_mx_records: bool | None = None
    mailbox_verified: bool | None = None
    is_catch_all: bool | None = None
    verified_at: datetime | None = None
    notes: str | None = None


class FounderEmailCreate(BaseModel):
    """Payload to manually add an email address to a founder."""

    email: EmailStr
    discovery_method: str | None = Field(default="manual_research", max_length=50)
    discovery_source_url: AnyHttpUrl | None = None
    confidence_score: float | None = Field(default=None, ge=0.0, le=1.0)
    discovered_at: datetime | None = None
    verification_status: EmailVerificationStatus = EmailVerificationStatus.UNVERIFIED
    domain_mx_checked: bool = False
    has_mx_records: bool | None = None
    mailbox_verified: bool | None = None
    is_catch_all: bool | None = None
    verified_at: datetime | None = None
    verification_notes: str | None = None

    @field_validator("discovery_method", "verification_notes")
    @classmethod
    def clean_optional_fields(cls, value: str | None) -> str | None:
        return clean_optional_str(value)

    @model_validator(mode="after")
    def validate_mx_not_mailbox_proof(self) -> "FounderEmailCreate":
        """Reject treating DNS/MX validation as proof of mailbox existence."""
        _enforce_mx_not_mailbox_proof(self.verification_status, self.mailbox_verified)
        if self.domain_mx_checked and self.mailbox_verified is None:
            self.mailbox_verified = False
        return self


class FounderEmailUpdate(BaseModel):
    """Payload to update verification or discovery metadata on an existing email."""

    discovery_method: str | None = Field(default=None, max_length=50)
    discovery_source_url: AnyHttpUrl | None = None
    confidence_score: float | None = Field(default=None, ge=0.0, le=1.0)
    verification_status: EmailVerificationStatus | None = None
    domain_mx_checked: bool | None = None
    has_mx_records: bool | None = None
    mailbox_verified: bool | None = None
    is_catch_all: bool | None = None
    verified_at: datetime | None = None
    verification_notes: str | None = None

    @field_validator("discovery_method", "verification_notes")
    @classmethod
    def clean_optional_fields(cls, value: str | None) -> str | None:
        return clean_optional_str(value)

    @model_validator(mode="after")
    def validate_mx_not_mailbox_proof(self) -> "FounderEmailUpdate":
        """Reject treating DNS/MX validation as proof of mailbox existence."""
        _enforce_mx_not_mailbox_proof(self.verification_status, self.mailbox_verified)
        return self


class FounderEmailRead(BaseModel):
    """Public representation of a founder email with separated discovery and verification."""

    id: uuid.UUID
    founder_id: uuid.UUID
    email: str
    discovery: EmailDiscoveryMetadata
    verification: EmailVerificationMetadata
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_orm_record(cls, record: Any) -> "FounderEmailRead":
        """Map ORM columns into separated discovery and verification structures."""
        return cls(
            id=record.id,
            founder_id=record.founder_id,
            email=record.email,
            discovery=EmailDiscoveryMetadata(
                method=record.discovery_method,
                source_url=record.discovery_source_url,
                confidence_score=(
                    float(record.confidence_score)
                    if record.confidence_score is not None
                    else None
                ),
                discovered_at=record.discovered_at,
            ),
            verification=EmailVerificationMetadata(
                status=EmailVerificationStatus(record.verification_status),
                domain_mx_checked=record.domain_mx_checked,
                has_mx_records=record.has_mx_records,
                mailbox_verified=record.mailbox_verified,
                is_catch_all=record.is_catch_all,
                verified_at=record.verified_at,
                notes=record.verification_notes,
            ),
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class FounderBase(BaseModel):
    """Shared validated founder fields."""

    name: str = Field(..., min_length=1, max_length=255)
    designation: str | None = Field(default=None, max_length=150)
    linkedin_url: AnyHttpUrl | None = None
    bio: str | None = None
    education: list[Any] = Field(default_factory=list)
    experience: list[Any] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    source_urls: list[AnyHttpUrl] = Field(default_factory=list)
    research_status: ResearchStatus = ResearchStatus.PENDING

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = clean_optional_str(value)
        if not cleaned:
            raise ValueError("Founder name cannot be blank.")
        return cleaned

    @field_validator("designation", "bio")
    @classmethod
    def clean_text(cls, value: str | None) -> str | None:
        return clean_optional_str(value)

    @field_validator("linkedin_url")
    @classmethod
    def validate_linkedin(cls, value: AnyHttpUrl | None) -> AnyHttpUrl | None:
        if value is None:
            return None
        normalize_linkedin_url(str(value))
        return value


class FounderCreate(FounderBase):
    """Payload to create a founder under an existing startup."""

    startup_id: uuid.UUID
    emails: list[FounderEmailCreate] = Field(default_factory=list)


class FounderUpdate(BaseModel):
    """Payload to enrich or update a founder's research data."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    designation: str | None = Field(default=None, max_length=150)
    linkedin_url: AnyHttpUrl | None = None
    bio: str | None = None
    education: list[Any] | None = None
    experience: list[Any] | None = None
    skills: list[str] | None = None
    source_urls: list[AnyHttpUrl] | None = None
    research_status: ResearchStatus | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = clean_optional_str(value)
        if not cleaned:
            raise ValueError("Founder name cannot be blank.")
        return cleaned

    @field_validator("designation", "bio")
    @classmethod
    def clean_text(cls, value: str | None) -> str | None:
        return clean_optional_str(value)

    @field_validator("linkedin_url")
    @classmethod
    def validate_linkedin(cls, value: AnyHttpUrl | None) -> AnyHttpUrl | None:
        if value is None:
            return None
        normalize_linkedin_url(str(value))
        return value


class FounderRead(BaseModel):
    """Standard founder response schema with missing-field reporting."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    startup_id: uuid.UUID
    name: str
    normalized_name: str
    designation: str | None
    linkedin_url: str | None
    normalized_linkedin_url: str | None
    bio: str | None
    education: list[Any]
    experience: list[Any]
    skills: list[str]
    source_urls: list[str]
    research_status: ResearchStatus
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def missing_fields(self) -> list[str]:
        """Tracked founder enrichment fields not yet populated."""
        return compute_founder_missing_fields(self)

    @computed_field
    @property
    def completeness_score(self) -> float:
        """Percentage of tracked founder enrichment fields populated."""
        return compute_completeness_score(
            len(FOUNDER_TRACKED_FIELDS), len(self.missing_fields)
        )


class FounderStartupSummary(BaseModel):
    """Compact startup summary nested inside founder detail responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    website: str | None
    normalized_domain: str | None
    company_linkedin_url: str | None
    industry: str | None
    location: str | None
    batch: str | None
    research_status: ResearchStatus


class FounderDetailRead(FounderRead):
    """Complete founder details including startup summary, emails, and email completeness."""

    startup: FounderStartupSummary | None = None
    emails: list[FounderEmailRead] = Field(default_factory=list)

    @computed_field
    @property
    def missing_fields(self) -> list[str]:
        """Tracked founder enrichment fields missing (including emails if empty)."""
        return compute_founder_missing_fields(self, email_count=len(self.emails))

    @computed_field
    @property
    def completeness_score(self) -> float:
        """Percentage of tracked founder enrichment fields (including emails) populated."""
        return compute_completeness_score(
            len(FOUNDER_TRACKED_FIELDS) + 1, len(self.missing_fields)
        )
