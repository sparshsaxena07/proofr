"""Service layer for running discovery matching, filtering, and updating match statuses."""

import math
import uuid
from decimal import Decimal

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.models.base import MatchStatus, ResearchStatus
from app.models.founder import Founder
from app.models.match import Match
from app.models.startup import Startup
from app.models.user_profile import UserProfile
from app.schemas.match import (
    MatchListResponse,
    MatchOverviewStats,
    MatchRead,
    MatchRunRequest,
    MatchRunSummary,
    MatchStatusUpdate,
    SortByOption,
    SortOrderOption,
)
from app.services.matching_engine import (
    build_candidate_semantic_text,
    build_user_semantic_text,
    evaluate_match,
)
from app.services.semantic_matcher import semantic_matcher


async def _get_active_profile(db: AsyncSession) -> UserProfile:
    profile = (
        await db.execute(
            select(UserProfile).order_by(UserProfile.created_at.asc()).limit(1)
        )
    ).scalar_one_or_none()
    if profile is None:
        raise NotFoundError(
            "No saved user profile found. Create and save your profile before running founder matching."
        )
    return profile


async def run_matches(
    db: AsyncSession, payload: MatchRunRequest | None = None
) -> MatchRunSummary:
    """Evaluate all startups/founders against the saved user profile and upsert Match records."""
    user = await _get_active_profile(db)

    startup_stmt = (
        select(Startup)
        .options(selectinload(Startup.founders))
        .order_by(Startup.created_at.asc())
    )
    if payload and payload.startup_ids:
        startup_stmt = startup_stmt.where(Startup.id.in_(payload.startup_ids))

    startups = (await db.execute(startup_stmt)).scalars().all()

    pairs: list[tuple[Startup, Founder | None]] = []
    for startup in startups:
        if startup.founders:
            for founder in startup.founders:
                pairs.append((startup, founder))
        else:
            pairs.append((startup, None))

    user_semantic_text = build_user_semantic_text(user)
    candidate_texts = [
        build_candidate_semantic_text(startup, founder) for startup, founder in pairs
    ]
    semantic_scores = semantic_matcher.compute_similarity_scores(
        user_semantic_text, candidate_texts
    )
    semantic_used = any(val is not None for val in semantic_scores)

    existing_matches = (
        await db.execute(
            select(Match).where(Match.user_profile_id == user.id)
        )
    ).scalars().all()
    existing_by_key: dict[tuple[uuid.UUID, uuid.UUID | None], Match] = {
        (m.startup_id, m.founder_id): m for m in existing_matches
    }

    matches_created = 0
    matches_updated = 0
    highest_score: float | None = None

    for idx, (startup, founder) in enumerate(pairs):
        evaluation = evaluate_match(
            user=user,
            startup=startup,
            founder=founder,
            semantic_similarity=semantic_scores[idx],
            semantic_model_name=semantic_matcher.model_name,
        )

        if highest_score is None or evaluation.score > highest_score:
            highest_score = evaluation.score

        key = (startup.id, founder.id if founder is not None else None)
        existing = existing_by_key.get(key)
        score_decimal = Decimal(f"{evaluation.score:.2f}")

        if existing is not None:
            existing.score = score_decimal
            existing.match_reasons = evaluation.match_reasons
            existing.score_breakdown = evaluation.score_breakdown
            matches_updated += 1
        else:
            db.add(
                Match(
                    user_profile_id=user.id,
                    startup_id=startup.id,
                    founder_id=founder.id if founder is not None else None,
                    score=score_decimal,
                    match_reasons=evaluation.match_reasons,
                    score_breakdown=evaluation.score_breakdown,
                    status=MatchStatus.SUGGESTED.value,
                )
            )
            matches_created += 1

    await db.commit()

    total_startups = (await db.execute(select(func.count(Startup.id)))).scalar_one()
    total_founders = (await db.execute(select(func.count(Founder.id)))).scalar_one()

    return MatchRunSummary(
        matches_created=matches_created,
        matches_updated=matches_updated,
        total_matches_evaluated=len(pairs),
        semantic_used=semantic_used,
        semantic_model=semantic_matcher.model_name if semantic_used else None,
        highest_score=highest_score,
        total_startups=total_startups,
        total_founders=total_founders,
    )


async def _get_overview_stats(
    db: AsyncSession, user_profile_id: uuid.UUID | None
) -> MatchOverviewStats:
    total_startups = (await db.execute(select(func.count(Startup.id)))).scalar_one()
    total_founders = (await db.execute(select(func.count(Founder.id)))).scalar_one()

    if user_profile_id is None:
        return MatchOverviewStats(
            total_available_startups=total_startups,
            total_available_founders=total_founders,
            total_generated_matches=0,
            highest_match_score=None,
            saved_count=0,
            dismissed_count=0,
        )

    match_agg = (
        await db.execute(
            select(
                func.count(Match.id),
                func.max(Match.score),
                func.count(
                    case((Match.status == MatchStatus.SAVED.value, 1), else_=None)
                ),
                func.count(
                    case((Match.status == MatchStatus.DISMISSED.value, 1), else_=None)
                ),
            ).where(Match.user_profile_id == user_profile_id)
        )
    ).one()

    total_matches, max_score, saved_count, dismissed_count = match_agg
    return MatchOverviewStats(
        total_available_startups=total_startups,
        total_available_founders=total_founders,
        total_generated_matches=total_matches,
        highest_match_score=float(max_score) if max_score is not None else None,
        saved_count=saved_count,
        dismissed_count=dismissed_count,
    )


async def list_matches(
    db: AsyncSession,
    *,
    page: int = 1,
    limit: int = 20,
    industry: str | None = None,
    batch: str | None = None,
    location: str | None = None,
    founder_name: str | None = None,
    min_score: float | None = None,
    max_score: float | None = None,
    research_status: ResearchStatus | None = None,
    status: MatchStatus | None = None,
    sort_by: SortByOption = "score",
    sort_order: SortOrderOption = "desc",
) -> MatchListResponse:
    """Retrieve saved matches with pagination, filters, sorting, and real overview stats."""
    profile = (
        await db.execute(
            select(UserProfile).order_by(UserProfile.created_at.asc()).limit(1)
        )
    ).scalar_one_or_none()

    summary = await _get_overview_stats(db, profile.id if profile else None)
    if profile is None:
        return MatchListResponse(
            items=[],
            total=0,
            page=page,
            limit=limit,
            pages=0,
            summary=summary,
        )

    filters = [Match.user_profile_id == profile.id]
    if industry:
        filters.append(Startup.industry.ilike(f"%{industry.strip()}%"))
    if batch:
        filters.append(Startup.batch.ilike(f"%{batch.strip()}%"))
    if location:
        filters.append(Startup.location.ilike(f"%{location.strip()}%"))
    if founder_name:
        filters.append(Founder.name.ilike(f"%{founder_name.strip()}%"))
    if min_score is not None:
        filters.append(Match.score >= Decimal(str(min_score)))
    if max_score is not None:
        filters.append(Match.score <= Decimal(str(max_score)))
    if research_status is not None:
        filters.append(
            func.coalesce(Founder.research_status, Startup.research_status)
            == research_status.value
        )
    if status is not None:
        filters.append(Match.status == status.value)

    count_stmt = (
        select(func.count(Match.id))
        .select_from(Match)
        .join(Startup, Match.startup_id == Startup.id)
        .outerjoin(Founder, Match.founder_id == Founder.id)
        .where(*filters)
    )
    total = (await db.execute(count_stmt)).scalar_one()

    sort_col = {
        "score": Match.score,
        "created_at": Match.created_at,
        "updated_at": Match.updated_at,
    }[sort_by]
    order_expr = sort_col.asc() if sort_order == "asc" else sort_col.desc()

    data_stmt = (
        select(Match)
        .join(Startup, Match.startup_id == Startup.id)
        .outerjoin(Founder, Match.founder_id == Founder.id)
        .options(selectinload(Match.startup), selectinload(Match.founder))
        .where(*filters)
        .order_by(order_expr, Startup.name.asc())
        .offset((page - 1) * limit)
        .limit(limit)
    )

    rows = (await db.execute(data_stmt)).scalars().all()
    pages = math.ceil(total / limit) if total > 0 else 0

    return MatchListResponse(
        items=[MatchRead.from_orm_record(m) for m in rows],
        total=total,
        page=page,
        limit=limit,
        pages=pages,
        summary=summary,
    )


async def get_match(db: AsyncSession, match_id: uuid.UUID) -> MatchRead:
    """Retrieve a single match record with full explanation."""
    stmt = (
        select(Match)
        .options(selectinload(Match.startup), selectinload(Match.founder))
        .where(Match.id == match_id)
    )
    match = (await db.execute(stmt)).scalar_one_or_none()
    if match is None:
        raise NotFoundError(f"Match '{match_id}' was not found.")
    return MatchRead.from_orm_record(match)


async def update_match_status(
    db: AsyncSession, match_id: uuid.UUID, payload: MatchStatusUpdate
) -> MatchRead:
    """Update a match's status (e.g., saved, dismissed, suggested)."""
    stmt = (
        select(Match)
        .options(selectinload(Match.startup), selectinload(Match.founder))
        .where(Match.id == match_id)
    )
    match = (await db.execute(stmt)).scalar_one_or_none()
    if match is None:
        raise NotFoundError(f"Match '{match_id}' was not found.")

    match.status = payload.status.value
    await db.commit()
    await db.refresh(match)
    return MatchRead.from_orm_record(match)
