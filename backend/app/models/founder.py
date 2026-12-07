"""Founder ORM model."""

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, ResearchStatus, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.founder_email import FounderEmail
    from app.models.generated_email import GeneratedEmail
    from app.models.match import Match
    from app.models.outreach import Outreach
    from app.models.startup import Startup


class Founder(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Startup founder linked to a startup record."""

    __tablename__ = "founders"
    __table_args__ = (
        UniqueConstraint(
            "startup_id",
            "normalized_name",
            name="uq_founders_startup_normalized_name",
        ),
        Index(
            "uq_founders_normalized_linkedin_url",
            "normalized_linkedin_url",
            unique=True,
            postgresql_where=text("normalized_linkedin_url IS NOT NULL"),
        ),
        Index("ix_founders_startup_id", "startup_id"),
        Index("ix_founders_designation", "designation"),
        Index("ix_founders_research_status", "research_status"),
        CheckConstraint(
            "research_status IN ('pending', 'in_progress', 'completed', 'needs_review')",
            name="research_status_valid",
        ),
    )

    startup_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("startups.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(255), nullable=False)
    designation: Mapped[str | None] = mapped_column(String(150), nullable=True)
    linkedin_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    normalized_linkedin_url: Mapped[str | None] = mapped_column(
        String(512), nullable=True
    )
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    education: Mapped[list[Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    experience: Mapped[list[Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    skills: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    source_urls: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    research_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=ResearchStatus.PENDING.value,
        server_default=text("'pending'"),
    )

    startup: Mapped["Startup"] = relationship(back_populates="founders")
    emails: Mapped[list["FounderEmail"]] = relationship(
        back_populates="founder",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    matches: Mapped[list["Match"]] = relationship(
        back_populates="founder",
        passive_deletes=True,
    )
    generated_emails: Mapped[list["GeneratedEmail"]] = relationship(
        back_populates="founder",
        passive_deletes=True,
    )
    outreach_records: Mapped[list["Outreach"]] = relationship(
        back_populates="founder",
        passive_deletes=True,
    )
