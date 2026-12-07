"""UserProfile ORM model."""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Index, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.gmail_connection import GmailConnection
    from app.models.generated_email import GeneratedEmail
    from app.models.match import Match
    from app.models.outreach import Outreach


class UserProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Outreach sender profile used for matching and email personalization."""

    __tablename__ = "user_profiles"
    __table_args__ = (Index("uq_user_profiles_email", "email", unique=True),)

    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    headline: Mapped[str | None] = mapped_column(String(300), nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    education: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    experience: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    skills: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    projects: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    certifications: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    interests: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    career_goals: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_industries: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    target_locations: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    target_roles: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    resume_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    resume_original_filename: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    resume_stored_filename: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    resume_content_type: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    resume_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    resume_uploaded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    portfolio_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    linkedin_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    github_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    leetcode_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    codeforces_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    other_links: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )

    matches: Mapped[list["Match"]] = relationship(
        back_populates="user_profile",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    generated_emails: Mapped[list["GeneratedEmail"]] = relationship(
        back_populates="user_profile",
        passive_deletes=True,
    )
    outreach_records: Mapped[list["Outreach"]] = relationship(
        back_populates="user_profile",
        passive_deletes=True,
    )
    gmail_connection: Mapped["GmailConnection | None"] = relationship(
        back_populates="user_profile",
        uselist=False,
        cascade="all, delete-orphan",
    )
