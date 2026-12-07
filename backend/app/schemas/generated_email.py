"""Schemas for Groq-powered personalized email drafts."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


EmailTone = Literal["professional", "friendly", "direct", "curious"]
EmailGoal = Literal[
    "career_guidance",
    "short_conversation",
    "startup_interest",
    "opportunity_exploration",
]


class GeneratedEmailContent(BaseModel):
    """Strict provider output; no unvalidated model text is persisted."""

    subject: str = Field(min_length=3, max_length=500)
    body: str = Field(min_length=50, max_length=2000)
    personalization_points: list[str] = Field(default_factory=list, max_length=8)
    evidence_used: list[str] = Field(default_factory=list, max_length=12)

    @field_validator("subject", "body", mode="before")
    @classmethod
    def clean_text(cls, value: Any) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Generated email text must be a non-empty string.")
        return value.strip()


class GeneratedEmailGenerateRequest(BaseModel):
    founder_id: uuid.UUID
    match_id: uuid.UUID | None = None
    tone: EmailTone = "professional"
    goal: EmailGoal = "short_conversation"


class GeneratedEmailEditRequest(BaseModel):
    subject: str = Field(min_length=1, max_length=500)
    body: str = Field(min_length=1, max_length=20000)


class GeneratedEmailRegenerateRequest(BaseModel):
    tone: EmailTone = "professional"
    goal: EmailGoal = "short_conversation"


class GeneratedEmailRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_profile_id: uuid.UUID
    startup_id: uuid.UUID
    founder_id: uuid.UUID
    founder_email_id: uuid.UUID | None
    match_id: uuid.UUID | None
    subject: str
    body: str
    tone: str | None
    personalization_points: list[str]
    evidence_used: list[str]
    status: str
    version: int
    provider: str | None
    model: str | None
    input_tokens: int | None
    output_tokens: int | None
    generation_status: str
    generation_error: str | None
    created_at: datetime
    updated_at: datetime


class GeneratedEmailListResponse(BaseModel):
    items: list[GeneratedEmailRead]

