"""Startup service layer: listing, filtering, CRUD, deduplication, and safe deletion."""

import math
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.models.base import ResearchStatus
from app.models.outreach import Outreach
from app.models.startup import Startup
from app.schemas.common import PaginatedResponse
from app.schemas.founder import FounderRead
from app.schemas.startup import (
    StartupCreate,
    StartupDetailRead,
    StartupRead,
    StartupUpdate,
)
from app.services.normalization import (
    extract_domain,
    merge_source_urls,
    normalize_linkedin_url,
    normalize_name,
)


async def _find_conflicting_startup(
    db: AsyncSession,
    *,
    normalized_name: str,
    normalized_domain: str | None,
    normalized_company_linkedin: str | None,
    exclude_id: uuid.UUID | None = None,
) -> Startup | None:
    conditions = [Startup.normalized_name == normalized_name]
    if normalized_domain is not None:
        conditions.append(Startup.normalized_domain == normalized_domain)
    if normalized_company_linkedin is not None:
        conditions.append(
            Startup.normalized_company_linkedin_url == normalized_company_linkedin
        )

    stmt = select(Startup).where(or_(*conditions))
    if exclude_id is not None:
        stmt = stmt.where(Startup.id != exclude_id)
    return (await db.execute(stmt.limit(1))).scalar_one_or_none()


async def list_startups(
    db: AsyncSession,
    *,
    page: int = 1,
    limit: int = 20,
    search: str | None = None,
    industry: str | None = None,
    location: str | None = None,
    batch: str | None = None,
    research_status: ResearchStatus | None = None,
) -> PaginatedResponse[StartupRead]:
    """Return paginated startups filtered by name search, industry, location, batch, and status."""
    filters = []
    if search:
        filters.append(Startup.name.ilike(f"%{search.strip()}%"))
    if industry:
        filters.append(Startup.industry.ilike(f"%{industry.strip()}%"))
    if location:
        filters.append(Startup.location.ilike(f"%{location.strip()}%"))
    if batch:
        filters.append(Startup.batch.ilike(f"%{batch.strip()}%"))
    if research_status is not None:
        filters.append(Startup.research_status == research_status.value)

    count_stmt = select(func.count(Startup.id))
    data_stmt = select(Startup).order_by(Startup.created_at.desc(), Startup.name.asc())
    if filters:
        count_stmt = count_stmt.where(*filters)
        data_stmt = data_stmt.where(*filters)

    total = (await db.execute(count_stmt)).scalar_one()
    offset = (page - 1) * limit
    rows = (await db.execute(data_stmt.offset(offset).limit(limit))).scalars().all()
    pages = math.ceil(total / limit) if total > 0 else 0

    return PaginatedResponse[StartupRead](
        items=[StartupRead.model_validate(row) for row in rows],
        total=total,
        page=page,
        limit=limit,
        pages=pages,
    )


async def get_startup(db: AsyncSession, startup_id: uuid.UUID) -> StartupDetailRead:
    """Return complete startup details including associated founders."""
    stmt = (
        select(Startup)
        .options(selectinload(Startup.founders))
        .where(Startup.id == startup_id)
    )
    startup = (await db.execute(stmt)).scalar_one_or_none()
    if startup is None:
        raise NotFoundError(f"Startup '{startup_id}' was not found.")

    base = StartupRead.model_validate(startup)
    return StartupDetailRead(
        **base.model_dump(exclude={"missing_fields", "completeness_score"}),
        founders=[FounderRead.model_validate(f) for f in startup.founders],
    )


async def create_startup(db: AsyncSession, payload: StartupCreate) -> StartupRead:
    """Create a startup with normalized name, domain, and LinkedIn URL."""
    norm_name = normalize_name(payload.name)
    website_str = str(payload.website) if payload.website is not None else None
    norm_domain = extract_domain(website_str)
    linkedin_str = (
        str(payload.company_linkedin_url)
        if payload.company_linkedin_url is not None
        else None
    )
    norm_linkedin = normalize_linkedin_url(linkedin_str)

    conflict = await _find_conflicting_startup(
        db,
        normalized_name=norm_name,
        normalized_domain=norm_domain,
        normalized_company_linkedin=norm_linkedin,
    )
    if conflict is not None:
        raise ConflictError(
            "A startup with the same normalized name, domain, or company LinkedIn URL already exists.",
            error_code="duplicate_startup",
            details={
                "existing_startup_id": str(conflict.id),
                "existing_name": conflict.name,
                "existing_domain": conflict.normalized_domain,
            },
        )

    startup = Startup(
        name=payload.name,
        normalized_name=norm_name,
        website=website_str,
        normalized_domain=norm_domain,
        company_linkedin_url=linkedin_str,
        normalized_company_linkedin_url=norm_linkedin,
        industry=payload.industry,
        description=payload.description,
        location=payload.location,
        batch=payload.batch,
        source_urls=merge_source_urls([], [str(u) for u in payload.source_urls]),
        research_status=payload.research_status.value,
    )
    db.add(startup)
    await db.commit()
    await db.refresh(startup)
    return StartupRead.model_validate(startup)


async def update_startup(
    db: AsyncSession, startup_id: uuid.UUID, payload: StartupUpdate
) -> StartupRead:
    """Update permitted startup fields, recalculating normalized values."""
    startup = (
        await db.execute(select(Startup).where(Startup.id == startup_id))
    ).scalar_one_or_none()
    if startup is None:
        raise NotFoundError(f"Startup '{startup_id}' was not found.")

    updates = payload.model_dump(exclude_unset=True)
    new_name = (
        updates["name"]
        if "name" in updates and updates["name"] is not None
        else startup.name
    )
    new_norm_name = normalize_name(new_name)

    if "website" in updates:
        new_website = str(updates["website"]) if updates["website"] is not None else None
    else:
        new_website = startup.website
    new_norm_domain = extract_domain(new_website)

    if "company_linkedin_url" in updates:
        new_linkedin = (
            str(updates["company_linkedin_url"])
            if updates["company_linkedin_url"] is not None
            else None
        )
    else:
        new_linkedin = startup.company_linkedin_url
    new_norm_linkedin = normalize_linkedin_url(new_linkedin)

    conflict = await _find_conflicting_startup(
        db,
        normalized_name=new_norm_name,
        normalized_domain=new_norm_domain,
        normalized_company_linkedin=new_norm_linkedin,
        exclude_id=startup.id,
    )
    if conflict is not None:
        raise ConflictError(
            "Updating this startup conflicts with an existing startup name, domain, or company LinkedIn URL.",
            error_code="duplicate_startup",
            details={"existing_startup_id": str(conflict.id)},
        )

    if "name" in updates and updates["name"] is not None:
        startup.name = new_name
        startup.normalized_name = new_norm_name
    if "website" in updates:
        startup.website = new_website
        startup.normalized_domain = new_norm_domain
    if "company_linkedin_url" in updates:
        startup.company_linkedin_url = new_linkedin
        startup.normalized_company_linkedin_url = new_norm_linkedin
    if "industry" in updates:
        startup.industry = updates["industry"]
    if "description" in updates:
        startup.description = updates["description"]
    if "location" in updates:
        startup.location = updates["location"]
    if "batch" in updates:
        startup.batch = updates["batch"]
    if "source_urls" in updates and updates["source_urls"] is not None:
        startup.source_urls = merge_source_urls(
            [], [str(u) for u in updates["source_urls"]]
        )
    if "research_status" in updates and updates["research_status"] is not None:
        startup.research_status = updates["research_status"].value

    await db.commit()
    await db.refresh(startup)
    return StartupRead.model_validate(startup)


async def delete_startup(db: AsyncSession, startup_id: uuid.UUID) -> None:
    """Safely delete a startup while protecting existing outreach history."""
    startup = (
        await db.execute(select(Startup).where(Startup.id == startup_id))
    ).scalar_one_or_none()
    if startup is None:
        raise NotFoundError(f"Startup '{startup_id}' was not found.")

    has_outreach = (
        await db.execute(
            select(Outreach.id).where(Outreach.startup_id == startup_id).limit(1)
        )
    ).scalar_one_or_none()
    if has_outreach is not None:
        raise ConflictError(
            "Cannot delete startup because outreach history references this startup.",
            error_code="outreach_history_protected",
        )

    await db.delete(startup)
    await db.commit()
