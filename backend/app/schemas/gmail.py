"""Schemas for Gmail connection and user-confirmed sending."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class GmailStatusRead(BaseModel):
    connected: bool
    email: EmailStr | None = None
    connected_at: datetime | None = None
    last_refreshed_at: datetime | None = None
    demo_mode: bool = True
    demo_recipient_email: EmailStr | None = None


class GmailConnectRead(BaseModel):
    authorization_url: str


class GmailSendRequest(BaseModel):
    founder_email_id: uuid.UUID
    confirmed: bool = Field(..., description="Must be true after the user confirms the send preview.")

    @field_validator("confirmed")
    @classmethod
    def require_confirmation(cls, value: bool) -> bool:
        if value is not True:
            raise ValueError("Explicit confirmation is required before sending.")
        return value


class GmailComposeRequest(BaseModel):
    founder_email_id: uuid.UUID
    use_demo_recipient: bool = False


class GmailSendPreview(BaseModel):
    generated_email_id: uuid.UUID
    founder_id: uuid.UUID
    startup_id: uuid.UUID
    founder_name: str
    startup_name: str
    recipient: EmailStr
    subject: str
    body: str
    demo_mode: bool = True
    demo_recipient_email: EmailStr | None = None
    send_allowed: bool = False
    restriction_message: str | None = None


class GmailSendRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    generated_email_id: uuid.UUID
    founder_id: uuid.UUID
    startup_id: uuid.UUID
    founder_email_id: uuid.UUID | None
    to_email: EmailStr
    subject_snapshot: str
    body_snapshot: str
    status: str
    provider_message_id: str | None
    sent_at: datetime | None
    replied_at: datetime | None
    error_message: str | None
    created_at: datetime
    founder_name: str | None = None
    startup_name: str | None = None
