"""Founder service layer: listing, filtering, CRUD, emails, and safe deletion."""

import math
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.models.base import EmailVerificationStatus, ResearchStatus
from app.models.founder import Founder
from app.models.founder_email import FounderEmail
from app.models.outreach import Outreach
from app.models.startup import Startup
from app.schemas.common import PaginatedResponse
from app.schemas.founder import (
    FounderCreate,
    FounderDetailRead,
    FounderEmailCreate,
    FounderEmailRead,
    FounderEmailUpdate,
    FounderRead,
    FounderStartupSummary,
    FounderUpdate,
)
from app.services.normalization import (
    merge_source_urls,
    normalize_email_syntax,
    normalize_linkedin_url,
    normalize_name,
)


async def _find_conflicting_founder(
    db: AsyncSession,
    *,
    startup_id: uuid.UUID,
    normalized_name: str,
    normalized_linkedin: str | None,
    exclude_id: uuid.UUID | None = None,
) -> Founder | None:
    conditions = [
        and_(
            Founder.startup_id == startup_id,
            Founder.normalized_name == normalized_name,
        )
    ]
    if normalized_linkedin is not None:
        conditions.append(Founder.normalized_linkedin_url == normalized_linkedin)

    stmt = select(Founder).where(or_(*conditions))
    if exclude_id is not None:
        stmt = stmt.where(Founder.id != exclude_id)
    return (await db.execute(stmt.limit(1))).scalar_one_or_none()


def _build_founder_email(
    founder_id: uuid.UUID, payload: FounderEmailCreate
) -> FounderEmail:
    discovered_at = payload.discovered_at or datetime.now(timezone.utc)
    return FounderEmail(
        founder_id=founder_id,
        email=normalize_email_syntax(str(payload.email)),
        discovery_method=payload.discovery_method,
        discovery_source_url=(
            str(payload.discovery_source_url)
            if payload.discovery_source_url is not None
            else None
        ),
        confidence_score=(
            Decimal(str(payload.confidence_score))
            if payload.confidence_score is not None
            else None
        ),
        discovered_at=discovered_at,
        verification_status=payload.verification_status.value,
        domain_mx_checked=payload.domain_mx_checked,
        has_mx_records=payload.has_mx_records,
        mailbox_verified=payload.mailbox_verified,
        is_catch_all=payload.is_catch_all,
        verified_at=payload.verified_at,
        verification_notes=payload.verification_notes,
    )


async def list_founders(
    db: AsyncSession,
    *,
    page: int = 1,
    limit: int = 20,
    search: str | None = None,
    startup_id: uuid.UUID | None = None,
    designation: str | None = None,
    research_status: ResearchStatus | None = None,
) -> PaginatedResponse[FounderRead]:
    """Return paginated founders filtered by name search, startup_id, designation, and status."""
    filters = []
    if search:
        filters.append(Founder.name.ilike(f"%{search.strip()}%"))
    if startup_id is not None:
        filters.append(Founder.startup_id == startup_id)
    if designation:
        filters.append(Founder.designation.ilike(f"%{designation.strip()}%"))
    if research_status is not None:
        filters.append(Founder.research_status == research_status.value)

    count_stmt = select(func.count(Founder.id))
    data_stmt = select(Founder).order_by(Founder.created_at.desc(), Founder.name.asc())
    if filters:
        count_stmt = count_stmt.where(*filters)
        data_stmt = data_stmt.where(*filters)

    total = (await db.execute(count_stmt)).scalar_one()
    offset = (page - 1) * limit
    rows = (await db.execute(data_stmt.offset(offset).limit(limit))).scalars().all()
    pages = math.ceil(total / limit) if total > 0 else 0

    return PaginatedResponse[FounderRead](
        items=[FounderRead.model_validate(row) for row in rows],
        total=total,
        page=page,
        limit=limit,
        pages=pages,
    )


async def get_founder(db: AsyncSession, founder_id: uuid.UUID) -> FounderDetailRead:
    """Return founder details including startup summary and email records."""
    stmt = (
        select(Founder)
        .options(
            selectinload(Founder.startup),
            selectinload(Founder.emails),
        )
        .where(Founder.id == founder_id)
    )
    founder = (await db.execute(stmt)).scalar_one_or_none()
    if founder is None:
        raise NotFoundError(f"Founder '{founder_id}' was not found.")

    base = FounderRead.model_validate(founder)
    return FounderDetailRead(
        **base.model_dump(exclude={"missing_fields", "completeness_score"}),
        startup=(
            FounderStartupSummary.model_validate(founder.startup)
            if founder.startup is not None
            else None
        ),
        emails=[FounderEmailRead.from_orm_record(item) for item in founder.emails],
    )


async def create_founder(db: AsyncSession, payload: FounderCreate) -> FounderDetailRead:
    """Create a founder for an existing startup with normalized name and LinkedIn URL."""
    startup = (
        await db.execute(select(Startup).where(Startup.id == payload.startup_id))
    ).scalar_one_or_none()
    if startup is None:
        raise NotFoundError(f"Startup '{payload.startup_id}' was not found.")

    norm_name = normalize_name(payload.name)
    linkedin_str = (
        str(payload.linkedin_url) if payload.linkedin_url is not None else None
    )
    norm_linkedin = normalize_linkedin_url(linkedin_str)

    conflict = await _find_conflicting_founder(
        db,
        startup_id=payload.startup_id,
        normalized_name=norm_name,
        normalized_linkedin=norm_linkedin,
    )
    if conflict is not None:
        raise ConflictError(
            "A founder with the same name for this startup or the same LinkedIn URL already exists.",
            error_code="duplicate_founder",
            details={"existing_founder_id": str(conflict.id)},
        )

    founder = Founder(
        startup_id=payload.startup_id,
        name=payload.name,
        normalized_name=norm_name,
        designation=payload.designation,
        linkedin_url=linkedin_str,
        normalized_linkedin_url=norm_linkedin,
        bio=payload.bio,
        education=payload.education,
        experience=payload.experience,
        skills=payload.skills,
        source_urls=merge_source_urls([], [str(u) for u in payload.source_urls]),
        research_status=payload.research_status.value,
    )
    db.add(founder)
    await db.flush()

    seen_emails: set[str] = set()
    for email_payload in payload.emails:
        norm_email = normalize_email_syntax(str(email_payload.email))
        if norm_email in seen_emails:
            continue
        seen_emails.add(norm_email)
        db.add(_build_founder_email(founder.id, email_payload))

    await db.commit()
    return await get_founder(db, founder.id)


async def update_founder(
    db: AsyncSession, founder_id: uuid.UUID, payload: FounderUpdate
) -> FounderRead:
    """Update permitted founder fields and handle duplicate conflicts."""
    founder = (
        await db.execute(select(Founder).where(Founder.id == founder_id))
    ).scalar_one_or_none()
    if founder is None:
        raise NotFoundError(f"Founder '{founder_id}' was not found.")

    updates = payload.model_dump(exclude_unset=True)
    new_name = (
        updates["name"]
        if "name" in updates and updates["name"] is not None
        else founder.name
    )
    new_norm_name = normalize_name(new_name)

    if "linkedin_url" in updates:
        new_linkedin = (
            str(updates["linkedin_url"])
            if updates["linkedin_url"] is not None
            else None
        )
    else:
        new_linkedin = founder.linkedin_url
    new_norm_linkedin = normalize_linkedin_url(new_linkedin)

    conflict = await _find_conflicting_founder(
        db,
        startup_id=founder.startup_id,
        normalized_name=new_norm_name,
        normalized_linkedin=new_norm_linkedin,
        exclude_id=founder.id,
    )
    if conflict is not None:
        raise ConflictError(
            "Updating this founder conflicts with an existing founder name or LinkedIn URL.",
            error_code="duplicate_founder",
            details={"existing_founder_id": str(conflict.id)},
        )

    if "name" in updates and updates["name"] is not None:
        founder.name = new_name
        founder.normalized_name = new_norm_name
    if "designation" in updates:
        founder.designation = updates["designation"]
    if "linkedin_url" in updates:
        founder.linkedin_url = new_linkedin
        founder.normalized_linkedin_url = new_norm_linkedin
    if "bio" in updates:
        founder.bio = updates["bio"]
    if "education" in updates and updates["education"] is not None:
        founder.education = updates["education"]
    if "experience" in updates and updates["experience"] is not None:
        founder.experience = updates["experience"]
    if "skills" in updates and updates["skills"] is not None:
        founder.skills = updates["skills"]
    if "source_urls" in updates and updates["source_urls"] is not None:
        founder.source_urls = merge_source_urls(
            [], [str(u) for u in updates["source_urls"]]
        )
    if "research_status" in updates and updates["research_status"] is not None:
        founder.research_status = updates["research_status"].value

    await db.commit()
    await db.refresh(founder)
    return FounderRead.model_validate(founder)


async def delete_founder(db: AsyncSession, founder_id: uuid.UUID) -> None:
    """Safely delete a founder while protecting existing outreach history."""
    founder = (
        await db.execute(select(Founder).where(Founder.id == founder_id))
    ).scalar_one_or_none()
    if founder is None:
        raise NotFoundError(f"Founder '{founder_id}' was not found.")

    has_outreach = (
        await db.execute(
            select(Outreach.id).where(Outreach.founder_id == founder_id).limit(1)
        )
    ).scalar_one_or_none()
    if has_outreach is not None:
        raise ConflictError(
            "Cannot delete founder because outreach history references this founder.",
            error_code="outreach_history_protected",
        )

    await db.delete(founder)
    await db.commit()


async def list_founder_emails(
    db: AsyncSession, founder_id: uuid.UUID
) -> list[FounderEmailRead]:
    """Return all email records associated with a founder."""
    founder_exists = (
        await db.execute(select(Founder.id).where(Founder.id == founder_id))
    ).scalar_one_or_none()
    if founder_exists is None:
        raise NotFoundError(f"Founder '{founder_id}' was not found.")

    stmt = (
        select(FounderEmail)
        .where(FounderEmail.founder_id == founder_id)
        .order_by(FounderEmail.created_at.asc())
    )
    records = (await db.execute(stmt)).scalars().all()
    return [FounderEmailRead.from_orm_record(record) for record in records]


async def add_founder_email(
    db: AsyncSession, founder_id: uuid.UUID, payload: FounderEmailCreate
) -> FounderEmailRead:
    """Manually attach a new email address to an existing founder."""
    founder_exists = (
        await db.execute(select(Founder.id).where(Founder.id == founder_id))
    ).scalar_one_or_none()
    if founder_exists is None:
        raise NotFoundError(f"Founder '{founder_id}' was not found.")

    norm_email = normalize_email_syntax(str(payload.email))
    existing = (
        await db.execute(
            select(FounderEmail).where(
                FounderEmail.founder_id == founder_id,
                FounderEmail.email == norm_email,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError(
            f"Email '{norm_email}' is already recorded for this founder.",
            error_code="duplicate_founder_email",
            details={"existing_email_id": str(existing.id)},
        )

    record = _build_founder_email(founder_id, payload)
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return FounderEmailRead.from_orm_record(record)


async def update_founder_email(
    db: AsyncSession,
    founder_id: uuid.UUID,
    email_id: uuid.UUID,
    payload: FounderEmailUpdate,
) -> FounderEmailRead:
    """Update email verification or discovery metadata while enforcing MX vs mailbox separation."""
    record = (
        await db.execute(
            select(FounderEmail).where(
                FounderEmail.id == email_id,
                FounderEmail.founder_id == founder_id,
            )
        )
    ).scalar_one_or_none()
    if record is None:
        raise NotFoundError(
            f"Email '{email_id}' for founder '{founder_id}' was not found."
        )

    updates = payload.model_dump(exclude_unset=True)

    next_status = (
        updates["verification_status"].value
        if "verification_status" in updates
        and updates["verification_status"] is not None
        else record.verification_status
    )
    next_mailbox_verified = (
        updates["mailbox_verified"]
        if "mailbox_verified" in updates
        else record.mailbox_verified
    )

    if (
        next_status == EmailVerificationStatus.DOMAIN_MX_VALID.value
        and next_mailbox_verified is True
    ):
        raise ConflictError(
            "DNS/MX validation does not prove mailbox existence; mailbox_verified cannot be true when verification_status is domain_mx_valid.",
            error_code="invalid_verification_state",
        )

    if "discovery_method" in updates:
        record.discovery_method = updates["discovery_method"]
    if "discovery_source_url" in updates:
        record.discovery_source_url = (
            str(updates["discovery_source_url"])
            if updates["discovery_source_url"] is not None
            else None
        )
    if "confidence_score" in updates:
        record.confidence_score = (
            Decimal(str(updates["confidence_score"]))
            if updates["confidence_score"] is not None
            else None
        )
    if "verification_status" in updates and updates["verification_status"] is not None:
        record.verification_status = updates["verification_status"].value
    if "domain_mx_checked" in updates and updates["domain_mx_checked"] is not None:
        record.domain_mx_checked = updates["domain_mx_checked"]
        if "mailbox_verified" not in updates and record.mailbox_verified is None:
            record.mailbox_verified = False
    if "has_mx_records" in updates:
        record.has_mx_records = updates["has_mx_records"]
    if "mailbox_verified" in updates:
        record.mailbox_verified = updates["mailbox_verified"]
    if "is_catch_all" in updates:
        record.is_catch_all = updates["is_catch_all"]
    if "verification_notes" in updates:
        record.verification_notes = updates["verification_notes"]

    if "verified_at" in updates:
        record.verified_at = updates["verified_at"]
    elif any(
        k in updates
        for k in (
            "verification_status",
            "domain_mx_checked",
            "has_mx_records",
            "mailbox_verified",
        )
    ):
        record.verified_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(record)
    return FounderEmailRead.from_orm_record(record)
