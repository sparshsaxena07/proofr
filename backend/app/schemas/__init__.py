"""Pydantic v2 schema exports."""

from app.schemas.common import PaginatedResponse
from app.schemas.csv_import import CsvImportSummary, CsvRowError
from app.schemas.dashboard import DashboardSummaryResponse, MissingDataSummary
from app.schemas.founder import (
    EmailDiscoveryMetadata,
    EmailVerificationMetadata,
    FounderCreate,
    FounderDetailRead,
    FounderEmailCreate,
    FounderEmailRead,
    FounderEmailUpdate,
    FounderRead,
    FounderStartupSummary,
    FounderUpdate,
)
from app.schemas.health import HealthResponse
from app.schemas.match import (
    MatchFounderSummary,
    MatchListResponse,
    MatchOverviewStats,
    MatchRead,
    MatchRunRequest,
    MatchRunSummary,
    MatchStartupSummary,
    MatchStatusUpdate,
)
from app.schemas.profile import (
    EducationEntry,
    ExperienceEntry,
    ProjectEntry,
    ResumeExtractionResponse,
    ResumeExtractRequest,
    ResumeMetadataRead,
    ResumeUploadResponse,
    UserProfileCreate,
    UserProfileRead,
    UserProfileUpdate,
)
from app.schemas.startup import (
    StartupCreate,
    StartupDetailRead,
    StartupRead,
    StartupUpdate,
)

__all__ = [
    "CsvImportSummary",
    "CsvRowError",
    "DashboardSummaryResponse",
    "EducationEntry",
    "EmailDiscoveryMetadata",
    "EmailVerificationMetadata",
    "ExperienceEntry",
    "FounderCreate",
    "FounderDetailRead",
    "FounderEmailCreate",
    "FounderEmailRead",
    "FounderEmailUpdate",
    "FounderRead",
    "FounderStartupSummary",
    "FounderUpdate",
    "HealthResponse",
    "MatchFounderSummary",
    "MatchListResponse",
    "MatchOverviewStats",
    "MatchRead",
    "MatchRunRequest",
    "MatchRunSummary",
    "MatchStartupSummary",
    "MatchStatusUpdate",
    "MissingDataSummary",
    "PaginatedResponse",
    "ProjectEntry",
    "ResumeExtractRequest",
    "ResumeExtractionResponse",
    "ResumeMetadataRead",
    "ResumeUploadResponse",
    "StartupCreate",
    "StartupDetailRead",
    "StartupRead",
    "StartupUpdate",
    "UserProfileCreate",
    "UserProfileRead",
    "UserProfileUpdate",
]
