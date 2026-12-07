"""Startup ORM model."""

from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Index, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, ResearchStatus, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.founder import Founder
    from app.models.generated_email import GeneratedEmail
    from app.models.match import Match
    from app.models.outreach import Outreach


class Startup(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Startup entity (batch represents accelerator batch, not funding stage)."""

    __tablename__ = "startups"
    __table_args__ = (
        Index("uq_startups_normalized_name", "normalized_name", unique=True),
        Index(
            "uq_startups_normalized_domain",
            "normalized_domain",
            unique=True,
            postgresql_where=text("normalized_domain IS NOT NULL"),
        ),
        Index(
            "uq_startups_normalized_company_linkedin_url",
            "normalized_company_linkedin_url",
            unique=True,
            postgresql_where=text("normalized_company_linkedin_url IS NOT NULL"),
        ),
        Index("ix_startups_industry", "industry"),
        Index("ix_startups_location", "location"),
        Index("ix_startups_batch", "batch"),
        Index("ix_startups_research_status", "research_status"),
        CheckConstraint(
            "research_status IN ('pending', 'in_progress', 'completed', 'needs_review')",
            name="research_status_valid",
        ),
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(255), nullable=False)
    website: Mapped[str | None] = mapped_column(String(512), nullable=True)
    normalized_domain: Mapped[str | None] = mapped_column(String(255), nullable=True)
    company_linkedin_url: Mapped[str | None] = mapped_column(
        String(512), nullable=True
    )
    normalized_company_linkedin_url: Mapped[str | None] = mapped_column(
        String(512), nullable=True
    )
    industry: Mapped[str | None] = mapped_column(String(150), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    location: Mapped[str | None] = mapped_column(String(150), nullable=True)
    batch: Mapped[str | None] = mapped_column(String(100), nullable=True)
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

    founders: Mapped[list["Founder"]] = relationship(
        back_populates="startup",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    matches: Mapped[list["Match"]] = relationship(
        back_populates="startup",
        passive_deletes=True,
    )
    generated_emails: Mapped[list["GeneratedEmail"]] = relationship(
        back_populates="startup",
        passive_deletes=True,
    )
    outreach_records: Mapped[list["Outreach"]] = relationship(
        back_populates="startup",
        passive_deletes=True,
    )
