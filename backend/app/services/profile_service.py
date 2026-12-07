"""User profile CRUD and secure PDF resume upload/extraction service."""

import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AppError, BadRequestError, ConflictError, NotFoundError
from app.models.user_profile import UserProfile
from app.schemas.profile import (
    ResumeExtractionResponse,
    ResumeUploadResponse,
    UserProfileCreate,
    UserProfileRead,
    UserProfileUpdate,
)
from app.services.normalization import normalize_email_syntax
from app.services.resume_parser import (
    extract_document_from_pdf,
    parse_resume_document,
    parse_resume_text,
    validate_pdf_bytes,
)

_SAFE_STORED_FILENAME_RE = re.compile(r"^[0-9a-f]{32}\.pdf$")


def _get_upload_dir() -> Path:
    settings = get_settings()
    upload_dir = Path(settings.RESUME_UPLOAD_DIR).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir


def _resolve_safe_resume_path(stored_filename: str) -> Path:
    """Validate server-generated filename and enforce upload-directory containment."""
    if not _SAFE_STORED_FILENAME_RE.match(stored_filename):
        raise BadRequestError("Invalid resume file identifier.")
    upload_dir = _get_upload_dir()
    target = (upload_dir / stored_filename).resolve()
    if target.parent != upload_dir:
        raise BadRequestError("Invalid resume file identifier.")
    return target


async def _get_single_profile(db: AsyncSession) -> UserProfile | None:
    stmt = select(UserProfile).order_by(UserProfile.created_at.asc()).limit(1)
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_profile(db: AsyncSession) -> UserProfileRead:
    """Retrieve the current user's profile."""
    profile = await _get_single_profile(db)
    if profile is None:
        raise NotFoundError("No user profile has been created yet.")
    return UserProfileRead.from_orm_record(profile)


def _attach_resume_metadata(
    profile: UserProfile,
    stored_filename: str,
    original_filename: str | None = None,
) -> None:
    path = _resolve_safe_resume_path(stored_filename)
    if not path.is_file():
        raise NotFoundError("Uploaded resume file could not be found.")
    stat = path.stat()
    profile.resume_stored_filename = stored_filename
    if original_filename:
        profile.resume_original_filename = Path(original_filename).name[:255]
    elif not profile.resume_original_filename:
        profile.resume_original_filename = "resume.pdf"
    profile.resume_content_type = "application/pdf"
    profile.resume_size_bytes = stat.st_size
    profile.resume_uploaded_at = profile.resume_uploaded_at or datetime.now(
        timezone.utc
    )


async def create_profile(
    db: AsyncSession, payload: UserProfileCreate
) -> UserProfileRead:
    """Create the user profile if one does not already exist."""
    existing = await _get_single_profile(db)
    if existing is not None:
        raise ConflictError(
            "A user profile already exists. Use PATCH /api/profile to update it.",
            error_code="profile_already_exists",
        )

    normalized_email = normalize_email_syntax(str(payload.email))
    profile = UserProfile(
        full_name=payload.full_name,
        email=normalized_email,
        phone=payload.phone,
        headline=payload.headline,
        bio=payload.bio,
        education=[e.model_dump() for e in payload.education],
        experience=[e.model_dump() for e in payload.experience],
        skills=payload.skills,
        projects=[p.model_dump() for p in payload.projects],
        certifications=payload.certifications,
        interests=payload.interests,
        career_goals=payload.career_goals,
        target_industries=payload.target_industries,
        target_locations=payload.target_locations,
        target_roles=payload.target_roles,
        portfolio_url=(
            str(payload.portfolio_url) if payload.portfolio_url is not None else None
        ),
        linkedin_url=(
            str(payload.linkedin_url) if payload.linkedin_url is not None else None
        ),
        github_url=(str(payload.github_url) if payload.github_url is not None else None),
        leetcode_url=(
            str(payload.leetcode_url) if payload.leetcode_url is not None else None
        ),
        codeforces_url=(
            str(payload.codeforces_url) if payload.codeforces_url is not None else None
        ),
        other_links=[str(url) for url in payload.other_links],
    )

    if payload.resume_stored_filename:
        _attach_resume_metadata(
            profile,
            payload.resume_stored_filename,
            payload.resume_original_filename,
        )

    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return UserProfileRead.from_orm_record(profile)


async def update_profile(
    db: AsyncSession, payload: UserProfileUpdate
) -> UserProfileRead:
    """Update existing user profile information."""
    profile = await _get_single_profile(db)
    if profile is None:
        raise NotFoundError("No user profile has been created yet.")

    updates = payload.model_dump(exclude_unset=True)

    if "email" in updates and updates["email"] is not None:
        norm_email = normalize_email_syntax(str(updates["email"]))
        conflict = (
            await db.execute(
                select(UserProfile).where(
                    UserProfile.email == norm_email,
                    UserProfile.id != profile.id,
                )
            )
        ).scalar_one_or_none()
        if conflict is not None:
            raise ConflictError(
                "Another profile already uses this email address.",
                error_code="duplicate_profile_email",
            )
        profile.email = norm_email

    if "full_name" in updates and updates["full_name"] is not None:
        profile.full_name = updates["full_name"]
    if "phone" in updates:
        profile.phone = updates["phone"]
    if "headline" in updates:
        profile.headline = updates["headline"]
    if "bio" in updates:
        profile.bio = updates["bio"]
    if "education" in updates and updates["education"] is not None:
        profile.education = [e.model_dump() for e in payload.education or []]
    if "experience" in updates and updates["experience"] is not None:
        profile.experience = [e.model_dump() for e in payload.experience or []]
    if "skills" in updates and updates["skills"] is not None:
        profile.skills = list(updates["skills"])
    if "projects" in updates and updates["projects"] is not None:
        profile.projects = [p.model_dump() for p in payload.projects or []]
    if "certifications" in updates and updates["certifications"] is not None:
        profile.certifications = list(updates["certifications"])
    if "interests" in updates and updates["interests"] is not None:
        profile.interests = list(updates["interests"])
    if "career_goals" in updates:
        profile.career_goals = updates["career_goals"]
    if "target_industries" in updates and updates["target_industries"] is not None:
        profile.target_industries = list(updates["target_industries"])
    if "target_locations" in updates and updates["target_locations"] is not None:
        profile.target_locations = list(updates["target_locations"])
    if "target_roles" in updates and updates["target_roles"] is not None:
        profile.target_roles = list(updates["target_roles"])
    if "portfolio_url" in updates:
        profile.portfolio_url = (
            str(updates["portfolio_url"])
            if updates["portfolio_url"] is not None
            else None
        )
    if "linkedin_url" in updates:
        profile.linkedin_url = (
            str(updates["linkedin_url"])
            if updates["linkedin_url"] is not None
            else None
        )
    for field_name in ("github_url", "leetcode_url", "codeforces_url"):
        if field_name in updates:
            setattr(
                profile,
                field_name,
                str(updates[field_name]) if updates[field_name] is not None else None,
            )
    if "other_links" in updates and updates["other_links"] is not None:
        profile.other_links = [str(url) for url in payload.other_links or []]
    if (
        "resume_stored_filename" in updates
        and updates["resume_stored_filename"] is not None
    ):
        _attach_resume_metadata(
            profile,
            updates["resume_stored_filename"],
            updates.get("resume_original_filename"),
        )

    await db.commit()
    await db.refresh(profile)
    return UserProfileRead.from_orm_record(profile)


async def upload_resume(
    db: AsyncSession, file: UploadFile
) -> ResumeUploadResponse:
    """Validate, safely store a PDF resume outside static dirs, and record metadata if profile exists."""
    settings = get_settings()

    safe_original_name = Path(file.filename or "resume.pdf").name
    if not safe_original_name.lower().endswith(".pdf"):
        raise BadRequestError("Only PDF files (.pdf) are allowed.")

    if file.content_type and file.content_type not in (
        "application/pdf",
        "application/x-pdf",
        "application/octet-stream",
    ):
        raise BadRequestError("Invalid content type. Only PDF files are accepted.")

    content = await file.read(settings.MAX_RESUME_SIZE_BYTES + 1)
    if len(content) > settings.MAX_RESUME_SIZE_BYTES:
        max_mb = settings.MAX_RESUME_SIZE_BYTES / (1024 * 1024)
        raise AppError(
            f"Resume file exceeds the {max_mb:.0f} MB maximum size limit.",
            status_code=413,
            error_code="file_too_large",
        )

    page_count = validate_pdf_bytes(content)

    stored_filename = f"{uuid.uuid4().hex}.pdf"
    target_path = _resolve_safe_resume_path(stored_filename)
    target_path.write_bytes(content)

    uploaded_at = datetime.now(timezone.utc)

    # Record file metadata on existing profile without modifying any profile text fields
    profile = await _get_single_profile(db)
    if profile is not None:
        profile.resume_original_filename = safe_original_name[:255]
        profile.resume_stored_filename = stored_filename
        profile.resume_content_type = "application/pdf"
        profile.resume_size_bytes = len(content)
        profile.resume_uploaded_at = uploaded_at
        await db.commit()

    return ResumeUploadResponse(
        original_filename=safe_original_name[:255],
        stored_filename=stored_filename,
        content_type="application/pdf",
        size_bytes=len(content),
        page_count=page_count,
        uploaded_at=uploaded_at,
    )


async def extract_resume(
    db: AsyncSession, stored_filename: str | None = None
) -> ResumeExtractionResponse:
    """Extract structured fields from a stored PDF resume without overwriting profile data."""
    target_name = stored_filename
    if not target_name:
        profile = await _get_single_profile(db)
        if profile is None or not profile.resume_stored_filename:
            raise NotFoundError(
                "No uploaded resume found. Upload a PDF resume before running extraction."
            )
        target_name = profile.resume_stored_filename

    pdf_path = _resolve_safe_resume_path(target_name)
    if not pdf_path.is_file():
        raise NotFoundError("Uploaded resume file was not found on the server.")

    document = extract_document_from_pdf(pdf_path)
    return parse_resume_document(document, stored_filename=target_name)
