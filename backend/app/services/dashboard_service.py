"""Dashboard summary service aggregating research and verification metrics."""

from sqlalchemy import case, exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.base import EmailVerificationStatus, ResearchStatus
from app.models.founder import Founder
from app.models.founder_email import FounderEmail
from app.models.startup import Startup
from app.schemas.dashboard import DashboardSummaryResponse, MissingDataSummary


async def get_dashboard_summary(db: AsyncSession) -> DashboardSummaryResponse:
    """Aggregate startup, founder, email verification, and missing-field metrics."""
    startup_stats = (
        await db.execute(
            select(
                func.count(Startup.id),
                func.count(
                    case(
                        (Startup.research_status == ResearchStatus.PENDING.value, 1),
                        else_=None,
                    )
                ),
                func.count(
                    case(
                        (
                            Startup.research_status == ResearchStatus.IN_PROGRESS.value,
                            1,
                        ),
                        else_=None,
                    )
                ),
                func.count(
                    case(
                        (Startup.research_status == ResearchStatus.COMPLETED.value, 1),
                        else_=None,
                    )
                ),
                func.count(
                    case(
                        (
                            Startup.research_status == ResearchStatus.NEEDS_REVIEW.value,
                            1,
                        ),
                        else_=None,
                    )
                ),
                func.count(case((Startup.website.is_(None), 1), else_=None)),
                func.count(
                    case((Startup.company_linkedin_url.is_(None), 1), else_=None)
                ),
                func.count(case((Startup.description.is_(None), 1), else_=None)),
            )
        )
    ).one()

    founder_stats = (
        await db.execute(
            select(
                func.count(Founder.id),
                func.count(
                    case(
                        (Founder.research_status == ResearchStatus.PENDING.value, 1),
                        else_=None,
                    )
                ),
                func.count(
                    case(
                        (
                            Founder.research_status == ResearchStatus.IN_PROGRESS.value,
                            1,
                        ),
                        else_=None,
                    )
                ),
                func.count(
                    case(
                        (Founder.research_status == ResearchStatus.COMPLETED.value, 1),
                        else_=None,
                    )
                ),
                func.count(
                    case(
                        (
                            Founder.research_status == ResearchStatus.NEEDS_REVIEW.value,
                            1,
                        ),
                        else_=None,
                    )
                ),
                func.count(case((Founder.linkedin_url.is_(None), 1), else_=None)),
                func.count(case((Founder.designation.is_(None), 1), else_=None)),
            )
        )
    ).one()

    founders_without_emails = (
        await db.execute(
            select(func.count(Founder.id)).where(
                ~exists(
                    select(FounderEmail.id).where(
                        FounderEmail.founder_id == Founder.id
                    )
                )
            )
        )
    ).scalar_one()

    email_stats = (
        await db.execute(
            select(
                func.count(FounderEmail.id),
                func.count(
                    case(
                        (
                            (
                                FounderEmail.verification_status
                                == EmailVerificationStatus.MAILBOX_VERIFIED.value
                            )
                            & (FounderEmail.mailbox_verified.is_(True)),
                            1,
                        ),
                        else_=None,
                    )
                ),
                func.count(
                    case(
                        (FounderEmail.domain_mx_checked.is_(True), 1),
                        else_=None,
                    )
                ),
            )
        )
    ).one()

    (
        total_startups,
        startups_pending,
        startups_in_progress,
        startups_completed,
        startups_needs_review,
        startups_missing_website,
        startups_missing_linkedin,
        startups_missing_description,
    ) = startup_stats

    (
        total_founders,
        founders_pending,
        founders_in_progress,
        founders_completed,
        founders_needs_review,
        founders_missing_linkedin,
        founders_missing_designation,
    ) = founder_stats

    total_emails, emails_verified, emails_mx_checked = email_stats
    emails_unverified = total_emails - emails_verified
    records_needing_review = startups_needs_review + founders_needs_review
    total_research_records = total_startups + total_founders
    completion_rate = (
        round(((startups_completed + founders_completed) / total_research_records) * 100.0, 2)
        if total_research_records > 0
        else 0.0
    )

    return DashboardSummaryResponse(
        total_startups=total_startups,
        total_founders=total_founders,
        total_founder_emails=total_emails,
        startups_pending_research=startups_pending,
        startups_in_progress=startups_in_progress,
        startups_completed=startups_completed,
        startups_needs_review=startups_needs_review,
        founders_pending_research=founders_pending,
        founders_in_progress=founders_in_progress,
        founders_completed=founders_completed,
        founders_needs_review=founders_needs_review,
        emails_verified=emails_verified,
        emails_unverified=emails_unverified,
        emails_domain_mx_checked=emails_mx_checked,
        records_needing_review=records_needing_review,
        research_completion_rate=completion_rate,
        missing_data_summary=MissingDataSummary(
            startups_missing_website=startups_missing_website,
            startups_missing_linkedin=startups_missing_linkedin,
            startups_missing_description=startups_missing_description,
            founders_missing_linkedin=founders_missing_linkedin,
            founders_missing_designation=founders_missing_designation,
            founders_without_emails=founders_without_emails,
        ),
    )
