"""Shared SQLAlchemy declarative base, mixins, and domain status enums."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, MetaData, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

POSTGRES_NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Declarative base with deterministic PostgreSQL constraint naming."""

    metadata = MetaData(naming_convention=POSTGRES_NAMING_CONVENTION)


class UUIDPrimaryKeyMixin:
    """UUID primary key mixin."""

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )


class TimestampMixin:
    """UTC creation and update timestamp mixin."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class ResearchStatus(StrEnum):
    """Research workflow state for startups and founders."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    NEEDS_REVIEW = "needs_review"


class EmailVerificationStatus(StrEnum):
    """Email verification state kept separate from discovery metadata."""

    UNVERIFIED = "unverified"
    SYNTAX_VALID = "syntax_valid"
    DOMAIN_MX_VALID = "domain_mx_valid"
    MAILBOX_VERIFIED = "mailbox_verified"
    CATCH_ALL = "catch_all"
    BOUNCED = "bounced"
    INVALID = "invalid"


class MatchStatus(StrEnum):
    """Lifecycle state for user-startup/founder matches."""

    PENDING = "pending"
    SUGGESTED = "suggested"
    SAVED = "saved"
    DISMISSED = "dismissed"
    CONTACTED = "contacted"


class GeneratedEmailStatus(StrEnum):
    """Draft lifecycle state for generated cold emails."""

    DRAFT = "draft"
    APPROVED = "approved"
    ARCHIVED = "archived"


class OutreachStatus(StrEnum):
    """Delivery and reply tracking state for outreach sends."""

    PENDING = "pending"
    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    REPLIED = "replied"
    BOUNCED = "bounced"
    FAILED = "failed"
    CANCELLED = "cancelled"
