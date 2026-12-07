"""FounderEmail ORM model separating discovery metadata from verification metadata."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import (
    Base,
    EmailVerificationStatus,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)

if TYPE_CHECKING:
    from app.models.founder import Founder
    from app.models.generated_email import GeneratedEmail
    from app.models.outreach import Outreach


class FounderEmail(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Email address belonging to a founder with separate discovery and verification state."""

    __tablename__ = "founder_emails"
    __table_args__ = (
        UniqueConstraint(
            "founder_id",
            "email",
            name="uq_founder_emails_founder_email",
        ),
        Index("ix_founder_emails_founder_id", "founder_id"),
        Index("ix_founder_emails_email", "email"),
        Index("ix_founder_emails_verification_status", "verification_status"),
        CheckConstraint(
            "verification_status IN ('unverified', 'syntax_valid', 'domain_mx_valid', 'mailbox_verified', 'catch_all', 'bounced', 'invalid')",
            name="verification_status_valid",
        ),
        CheckConstraint(
            "NOT (verification_status = 'domain_mx_valid' AND mailbox_verified = true)",
            name="mx_not_mailbox_proof",
        ),
    )

    founder_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("founders.id", ondelete="CASCADE"),
        nullable=False,
    )
    email: Mapped[str] = mapped_column(String(320), nullable=False)

    # Discovery metadata (kept separate from verification status)
    discovery_method: Mapped[str | None] = mapped_column(String(50), nullable=True)
    discovery_source_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    confidence_score: Mapped[Decimal | None] = mapped_column(
        Numeric(4, 3), nullable=True
    )
    discovered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Verification metadata (DNS/MX records never imply mailbox existence)
    verification_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=EmailVerificationStatus.UNVERIFIED.value,
        server_default=text("'unverified'"),
    )
    domain_mx_checked: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    has_mx_records: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    mailbox_verified: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    is_catch_all: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    verification_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    founder: Mapped["Founder"] = relationship(back_populates="emails")
    generated_emails: Mapped[list["GeneratedEmail"]] = relationship(
        back_populates="founder_email",
        passive_deletes=True,
    )
    outreach_records: Mapped[list["Outreach"]] = relationship(
        back_populates="founder_email",
        passive_deletes=True,
    )
