"""GeneratedEmail ORM model."""

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, GeneratedEmailStatus, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.founder import Founder
    from app.models.founder_email import FounderEmail
    from app.models.match import Match
    from app.models.outreach import Outreach
    from app.models.startup import Startup
    from app.models.user_profile import UserProfile


class GeneratedEmail(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Personalized cold email draft generated for a founder."""

    __tablename__ = "generated_emails"
    __table_args__ = (
        Index("ix_generated_emails_user_profile_id", "user_profile_id"),
        Index("ix_generated_emails_startup_id", "startup_id"),
        Index("ix_generated_emails_founder_id", "founder_id"),
        Index("ix_generated_emails_founder_email_id", "founder_email_id"),
        Index("ix_generated_emails_match_id", "match_id"),
        Index("ix_generated_emails_status", "status"),
        CheckConstraint(
            "status IN ('draft', 'approved', 'archived')",
            name="status_valid",
        ),
        CheckConstraint(
            "generation_status IN ('generated', 'failed')",
            name="generation_status_valid",
        ),
        CheckConstraint("version >= 1", name="version_positive"),
    )

    user_profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    startup_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("startups.id", ondelete="CASCADE"),
        nullable=False,
    )
    founder_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("founders.id", ondelete="CASCADE"),
        nullable=False,
    )
    founder_email_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("founder_emails.id", ondelete="SET NULL"),
        nullable=True,
    )
    match_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("matches.id", ondelete="SET NULL"),
        nullable=True,
    )
    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    tone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    personalization_points: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    evidence_used: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=GeneratedEmailStatus.DRAFT.value,
        server_default=text("'draft'"),
    )
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )
    provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    generation_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="generated", server_default=text("'generated'")
    )
    generation_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    user_profile: Mapped["UserProfile"] = relationship(
        back_populates="generated_emails"
    )
    startup: Mapped["Startup"] = relationship(back_populates="generated_emails")
    founder: Mapped["Founder"] = relationship(back_populates="generated_emails")
    founder_email: Mapped["FounderEmail | None"] = relationship(
        back_populates="generated_emails"
    )
    match: Mapped["Match | None"] = relationship(back_populates="generated_emails")
    outreach_records: Mapped[list["Outreach"]] = relationship(
        back_populates="generated_email",
        passive_deletes=True,
    )
