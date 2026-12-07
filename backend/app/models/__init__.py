"""Export SQLAlchemy models for Alembic metadata discovery."""

from app.models.base import (
    Base,
    EmailVerificationStatus,
    GeneratedEmailStatus,
    MatchStatus,
    OutreachStatus,
    ResearchStatus,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from app.models.founder import Founder
from app.models.founder_email import FounderEmail
from app.models.generated_email import GeneratedEmail
from app.models.gmail_connection import GmailConnection
from app.models.match import Match
from app.models.outreach import Outreach
from app.models.startup import Startup
from app.models.user_profile import UserProfile

__all__ = [
    "Base",
    "EmailVerificationStatus",
    "Founder",
    "FounderEmail",
    "GeneratedEmail",
    "GeneratedEmailStatus",
    "GmailConnection",
    "Match",
    "MatchStatus",
    "Outreach",
    "OutreachStatus",
    "ResearchStatus",
    "Startup",
    "TimestampMixin",
    "UUIDPrimaryKeyMixin",
    "UserProfile",
]
