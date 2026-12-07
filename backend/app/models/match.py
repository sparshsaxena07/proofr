"""Match ORM model linking user profiles to startups and optional founders."""

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, String, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, MatchStatus, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.founder import Founder
    from app.models.generated_email import GeneratedEmail
    from app.models.startup import Startup
    from app.models.user_profile import UserProfile


class Match(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Relevance match between a user profile and a startup/founder."""

    __tablename__ = "matches"
    __table_args__ = (
        Index(
            "uq_matches_profile_startup_founder",
            "user_profile_id",
            "startup_id",
            "founder_id",
            unique=True,
            postgresql_where=text("founder_id IS NOT NULL"),
        ),
        Index(
            "uq_matches_profile_startup_no_founder",
            "user_profile_id",
            "startup_id",
            unique=True,
            postgresql_where=text("founder_id IS NULL"),
        ),
        Index("ix_matches_user_profile_id", "user_profile_id"),
        Index("ix_matches_startup_id", "startup_id"),
        Index("ix_matches_founder_id", "founder_id"),
        Index("ix_matches_user_profile_score", "user_profile_id", "score"),
        Index("ix_matches_status", "status"),
        CheckConstraint(
            "status IN ('pending', 'suggested', 'saved', 'dismissed', 'contacted')",
            name="status_valid",
        ),
        CheckConstraint("score >= 0 AND score <= 100", name="score_range"),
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
    founder_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("founders.id", ondelete="SET NULL"),
        nullable=True,
    )
    score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    match_reasons: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    score_breakdown: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=MatchStatus.PENDING.value,
        server_default=text("'pending'"),
    )

    user_profile: Mapped["UserProfile"] = relationship(back_populates="matches")
    startup: Mapped["Startup"] = relationship(back_populates="matches")
    founder: Mapped["Founder | None"] = relationship(back_populates="matches")
    generated_emails: Mapped[list["GeneratedEmail"]] = relationship(
        back_populates="match",
        passive_deletes=True,
    )
