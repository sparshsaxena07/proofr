"""CSV import service for startups, founders, and optional founder emails.

Transaction behavior:
    Uses **row-level savepoint transactions** (`db.begin_nested()`) inside a single
    database session, committed once all rows are processed. If any row fails
    validation or violates a constraint, only that row's savepoint rolls back and
    is recorded in `failed_rows`, preventing partial writes or silent corruption
    while allowing valid rows to succeed.
"""

import csv
import io
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError
from app.models.base import EmailVerificationStatus, ResearchStatus
from app.models.founder import Founder
from app.models.founder_email import FounderEmail
from app.models.startup import Startup
from app.schemas.csv_import import CsvImportSummary, CsvRowError
from app.services.normalization import (
    clean_optional_str,
    extract_domain,
    merge_source_urls,
    normalize_email_syntax,
    normalize_linkedin_url,
    normalize_name,
    validate_http_url,
)

EXPECTED_COLUMNS = {
    "startup_name",
    "batch",
    "company_linkedin_url",
    "website",
    "industry",
    "description",
    "location",
    "founder_name",
    "designation",
    "founder_linkedin_url",
    "source_url",
    "email",
}


@dataclass(slots=True)
class ParsedCsvRow:
    """Validated and normalized representation of a single CSV import row."""

    startup_name: str
    normalized_startup_name: str
    batch: str | None
    company_linkedin_url: str | None
    normalized_company_linkedin_url: str | None
    website: str | None
    normalized_domain: str | None
    industry: str | None
    description: str | None
    location: str | None
    founder_name: str | None
    normalized_founder_name: str | None
    designation: str | None
    founder_linkedin_url: str | None
    normalized_linkedin_url: str | None
    source_url: str | None
    email: str | None


def _normalize_headers(raw_row: dict[str | None, str | None]) -> dict[str, str | None]:
    cleaned: dict[str, str | None] = {}
    for key, value in raw_row.items():
        if key is None:
            continue
        norm_key = key.strip().lower().replace(" ", "_")
        if norm_key in EXPECTED_COLUMNS:
            cleaned[norm_key] = clean_optional_str(value)
    return cleaned


def _validate_and_parse_row(row_data: dict[str, str | None]) -> ParsedCsvRow:
    startup_name = row_data.get("startup_name")
    if not startup_name:
        raise ValueError("Missing required 'startup_name' value.")

    website = validate_http_url(row_data.get("website"))
    normalized_domain = extract_domain(website)

    company_linkedin_url = validate_http_url(row_data.get("company_linkedin_url"))
    normalized_company_linkedin_url = normalize_linkedin_url(company_linkedin_url)

    source_url = validate_http_url(row_data.get("source_url"))

    founder_name = row_data.get("founder_name")
    designation = row_data.get("designation")
    founder_linkedin_raw = row_data.get("founder_linkedin_url")
    email_raw = row_data.get("email")

    if not founder_name and any([designation, founder_linkedin_raw, email_raw]):
        raise ValueError(
            "founder_name is required when designation, founder_linkedin_url, or email is provided."
        )

    founder_linkedin_url = validate_http_url(founder_linkedin_raw)
    normalized_linkedin = normalize_linkedin_url(founder_linkedin_url)
    normalized_email = normalize_email_syntax(email_raw) if email_raw else None

    return ParsedCsvRow(
        startup_name=startup_name,
        normalized_startup_name=normalize_name(startup_name),
        batch=row_data.get("batch"),
        company_linkedin_url=company_linkedin_url,
        normalized_company_linkedin_url=normalized_company_linkedin_url,
        website=website,
        normalized_domain=normalized_domain,
        industry=row_data.get("industry"),
        description=row_data.get("description"),
        location=row_data.get("location"),
        founder_name=founder_name,
        normalized_founder_name=(
            normalize_name(founder_name) if founder_name else None
        ),
        designation=designation,
        founder_linkedin_url=founder_linkedin_url,
        normalized_linkedin_url=normalized_linkedin,
        source_url=source_url,
        email=normalized_email,
    )


async def _find_existing_startup(
    db: AsyncSession, parsed: ParsedCsvRow
) -> Startup | None:
    conditions = [Startup.normalized_name == parsed.normalized_startup_name]
    if parsed.normalized_domain is not None:
        conditions.append(Startup.normalized_domain == parsed.normalized_domain)
    if parsed.normalized_company_linkedin_url is not None:
        conditions.append(
            Startup.normalized_company_linkedin_url
            == parsed.normalized_company_linkedin_url
        )

    return (
        await db.execute(select(Startup).where(or_(*conditions)).limit(1))
    ).scalar_one_or_none()


async def _find_existing_founder(
    db: AsyncSession, startup: Startup, parsed: ParsedCsvRow
) -> Founder | None:
    if parsed.normalized_linkedin_url is not None:
        by_linkedin = (
            await db.execute(
                select(Founder).where(
                    Founder.normalized_linkedin_url == parsed.normalized_linkedin_url
                )
            )
        ).scalar_one_or_none()
        if by_linkedin is not None:
            if by_linkedin.startup_id != startup.id:
                raise ValueError(
                    f"founder_linkedin_url '{parsed.founder_linkedin_url}' already belongs to another startup."
                )
            return by_linkedin

    assert parsed.normalized_founder_name is not None
    return (
        await db.execute(
            select(Founder).where(
                Founder.startup_id == startup.id,
                Founder.normalized_name == parsed.normalized_founder_name,
            )
        )
    ).scalar_one_or_none()


async def import_startups_csv(db: AsyncSession, content: bytes) -> CsvImportSummary:
    """Parse, validate, deduplicate, and idempotently import startups/founders/emails."""
    if not content or not content.strip():
        raise BadRequestError("Uploaded CSV file is empty.")

    try:
        decoded = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise BadRequestError("CSV file must be UTF-8 encoded.") from exc

    reader = csv.DictReader(io.StringIO(decoded))
    if not reader.fieldnames:
        raise BadRequestError("CSV file must include a header row.")

    normalized_headers = {
        h.strip().lower().replace(" ", "_") for h in reader.fieldnames if h
    }
    if "startup_name" not in normalized_headers:
        raise BadRequestError("CSV header must contain a 'startup_name' column.")

    total_rows_processed = 0
    startups_created = 0
    startups_reused = 0
    founders_created = 0
    founders_reused = 0
    emails_created = 0
    duplicate_emails_skipped = 0
    failed_rows: list[CsvRowError] = []

    for row_number, raw_row in enumerate(reader, start=2):
        if not any(clean_optional_str(v) for v in raw_row.values()):
            continue

        total_rows_processed += 1
        canonical = _normalize_headers(raw_row)

        try:
            parsed = _validate_and_parse_row(canonical)
        except ValueError as exc:
            failed_rows.append(
                CsvRowError(row_number=row_number, reason=str(exc), raw_data=canonical)
            )
            continue

        startup_sources = [parsed.source_url] if parsed.source_url is not None else []
        founder_sources = [parsed.source_url] if parsed.source_url is not None else []

        try:
            row_startups_created = 0
            row_startups_reused = 0
            row_founders_created = 0
            row_founders_reused = 0
            row_emails_created = 0
            row_emails_skipped = 0

            async with db.begin_nested():
                startup = await _find_existing_startup(db, parsed)
                if startup is None:
                    startup = Startup(
                        name=parsed.startup_name,
                        normalized_name=parsed.normalized_startup_name,
                        website=parsed.website,
                        normalized_domain=parsed.normalized_domain,
                        company_linkedin_url=parsed.company_linkedin_url,
                        normalized_company_linkedin_url=parsed.normalized_company_linkedin_url,
                        industry=parsed.industry,
                        description=parsed.description,
                        location=parsed.location,
                        batch=parsed.batch,
                        source_urls=merge_source_urls([], startup_sources),
                        research_status=ResearchStatus.PENDING.value,
                    )
                    db.add(startup)
                    await db.flush()
                    row_startups_created = 1
                else:
                    if startup_sources:
                        startup.source_urls = merge_source_urls(
                            startup.source_urls, startup_sources
                        )
                    if startup.batch is None and parsed.batch is not None:
                        startup.batch = parsed.batch
                    if (
                        startup.company_linkedin_url is None
                        and parsed.company_linkedin_url is not None
                    ):
                        startup.company_linkedin_url = parsed.company_linkedin_url
                        startup.normalized_company_linkedin_url = (
                            parsed.normalized_company_linkedin_url
                        )
                    if startup.website is None and parsed.website is not None:
                        startup.website = parsed.website
                        startup.normalized_domain = parsed.normalized_domain
                    row_startups_reused = 1

                if parsed.founder_name:
                    founder = await _find_existing_founder(db, startup, parsed)
                    if founder is None:
                        assert parsed.normalized_founder_name is not None
                        founder = Founder(
                            startup_id=startup.id,
                            name=parsed.founder_name,
                            normalized_name=parsed.normalized_founder_name,
                            designation=parsed.designation,
                            linkedin_url=parsed.founder_linkedin_url,
                            normalized_linkedin_url=parsed.normalized_linkedin_url,
                            source_urls=merge_source_urls([], founder_sources),
                            research_status=ResearchStatus.PENDING.value,
                        )
                        db.add(founder)
                        await db.flush()
                        row_founders_created = 1
                    else:
                        if founder_sources:
                            founder.source_urls = merge_source_urls(
                                founder.source_urls, founder_sources
                            )
                        row_founders_reused = 1

                    if parsed.email is not None:
                        existing_email = (
                            await db.execute(
                                select(FounderEmail).where(
                                    FounderEmail.founder_id == founder.id,
                                    FounderEmail.email == parsed.email,
                                )
                            )
                        ).scalar_one_or_none()
                        if existing_email is None:
                            db.add(
                                FounderEmail(
                                    founder_id=founder.id,
                                    email=parsed.email,
                                    discovery_method="csv_import",
                                    discovery_source_url=parsed.source_url,
                                    discovered_at=datetime.now(timezone.utc),
                                    verification_status=EmailVerificationStatus.UNVERIFIED.value,
                                    domain_mx_checked=False,
                                    mailbox_verified=False,
                                    verification_notes="Imported from CSV; email syntax validated only.",
                                )
                            )
                            await db.flush()
                            row_emails_created = 1
                        else:
                            row_emails_skipped = 1

            startups_created += row_startups_created
            startups_reused += row_startups_reused
            founders_created += row_founders_created
            founders_reused += row_founders_reused
            emails_created += row_emails_created
            duplicate_emails_skipped += row_emails_skipped
        except ValueError as exc:
            failed_rows.append(
                CsvRowError(row_number=row_number, reason=str(exc), raw_data=canonical)
            )

    if total_rows_processed == 0:
        raise BadRequestError("CSV file contains no data rows.")

    await db.commit()

    return CsvImportSummary(
        total_rows_processed=total_rows_processed,
        startups_created=startups_created,
        startups_reused=startups_reused,
        founders_created=founders_created,
        founders_reused=founders_reused,
        emails_created=emails_created,
        duplicate_emails_skipped=duplicate_emails_skipped,
        failed_rows=failed_rows,
    )
