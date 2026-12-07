"""Outreach ORM model preserving historical outreach records via RESTRICT."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, OutreachStatus, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.founder import Founder
    from app.models.founder_email import FounderEmail
    from app.models.generated_email import GeneratedEmail
    from app.models.startup import Startup
    from app.models.user_profile import UserProfile


class Outreach(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Outreach execution and delivery log. Foreign keys use RESTRICT to preserve audit history."""

    __tablename__ = "outreach"
    __table_args__ = (
        Index("ix_outreach_user_profile_status", "user_profile_id", "status"),
        Index("ix_outreach_generated_email_id", "generated_email_id"),
        Index("ix_outreach_startup_id", "startup_id"),
        Index("ix_outreach_founder_id", "founder_id"),
        Index("ix_outreach_founder_email_id", "founder_email_id"),
        Index("ix_outreach_to_email", "to_email"),
        Index("ix_outreach_created_at", "created_at"),
        Index(
            "uq_outreach_provider_message_id",
            "provider_message_id",
            unique=True,
            postgresql_where=text("provider_message_id IS NOT NULL"),
        ),
        CheckConstraint(
            "status IN ('pending', 'queued', 'sent', 'delivered', 'replied', 'bounced', 'failed', 'cancelled')",
            name="status_valid",
        ),
        CheckConstraint("follow_up_number >= 0", name="follow_up_non_negative"),
    )

    user_profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    generated_email_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("generated_emails.id", ondelete="RESTRICT"),
        nullable=False,
    )
    startup_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("startups.id", ondelete="RESTRICT"),
        nullable=False,
    )
    founder_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("founders.id", ondelete="RESTRICT"),
        nullable=False,
    )
    founder_email_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("founder_emails.id", ondelete="SET NULL"),
        nullable=True,
    )
    to_email: Mapped[str] = mapped_column(String(320), nullable=False)
    subject_snapshot: Mapped[str] = mapped_column(String(500), nullable=False)
    body_snapshot: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=OutreachStatus.PENDING.value,
        server_default=text("'pending'"),
    )
    provider_message_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    follow_up_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    replied_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    bounced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    user_profile: Mapped["UserProfile"] = relationship(back_populates="outreach_records")
    generated_email: Mapped["GeneratedEmail"] = relationship(
        back_populates="outreach_records"
    )
    startup: Mapped["Startup"] = relationship(back_populates="outreach_records")
    founder: Mapped["Founder"] = relationship(back_populates="outreach_records")
    founder_email: Mapped["FounderEmail | None"] = relationship(
        back_populates="outreach_records"
    )
