"""PostgreSQL schema, constraints, indexes, and relationship tests."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Founder,
    FounderEmail,
    GeneratedEmail,
    Match,
    Outreach,
    Startup,
    UserProfile,
)


@pytest.mark.asyncio
async def test_all_seven_tables_exist(db_session: AsyncSession) -> None:
    """Verify all seven required tables exist in PostgreSQL."""
    result = await db_session.execute(
        text(
            "SELECT tablename FROM pg_tables "
            "WHERE schemaname = 'public'"
        )
    )
    tables = {row[0] for row in result.fetchall()}
    expected = {
        "startups",
        "founders",
        "founder_emails",
        "user_profiles",
        "matches",
        "generated_emails",
        "outreach",
    }
    assert expected.issubset(tables)


@pytest.mark.asyncio
async def test_uuids_generated_and_nullable_fields_supported(
    db_session: AsyncSession,
) -> None:
    """Verify UUID PK generation, default statuses, and nullable LinkedIn/domain/email FKs."""
    s1 = Startup(
        name="Alpha Labs",
        normalized_name="alpha labs",
        website=None,
        normalized_domain=None,
        batch="W24",
    )
    s2 = Startup(
        name="Beta Labs",
        normalized_name="beta labs",
        website=None,
        normalized_domain=None,
    )
    db_session.add_all([s1, s2])
    await db_session.flush()

    assert isinstance(s1.id, uuid.UUID)
    assert isinstance(s2.id, uuid.UUID)
    assert s1.id != s2.id
    assert s1.research_status == "pending"
    assert s1.batch == "W24"

    # Multiple founders with NULL linkedin_url must be allowed
    f1 = Founder(
        startup_id=s1.id,
        name="Founder One",
        normalized_name="founder one",
        linkedin_url=None,
        normalized_linkedin_url=None,
    )
    f2 = Founder(
        startup_id=s2.id,
        name="Founder Two",
        normalized_name="founder two",
        linkedin_url=None,
        normalized_linkedin_url=None,
    )
    db_session.add_all([f1, f2])
    await db_session.flush()

    assert isinstance(f1.id, uuid.UUID)
    assert f1.research_status == "pending"

    # GeneratedEmail with nullable founder_email_id and match_id
    user = UserProfile(full_name="Test Sender", email="sender@example.com")
    db_session.add(user)
    await db_session.flush()

    draft = GeneratedEmail(
        user_profile_id=user.id,
        startup_id=s1.id,
        founder_id=f1.id,
        founder_email_id=None,
        match_id=None,
        subject="Hello",
        body="Draft body",
    )
    db_session.add(draft)
    await db_session.flush()
    assert isinstance(draft.id, uuid.UUID)
    assert draft.status == "draft"
    assert draft.version == 1
    await db_session.commit()


@pytest.mark.asyncio
async def test_startup_normalized_name_uniqueness(db_session: AsyncSession) -> None:
    """Duplicate startups with the same normalized_name must be rejected."""
    db_session.add(Startup(name="Acme India", normalized_name="acme india"))
    await db_session.commit()

    db_session.add(Startup(name="ACME INDIA", normalized_name="acme india"))
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_duplicate_founders_in_same_startup_rejected(
    db_session: AsyncSession,
) -> None:
    """Duplicate (startup_id, normalized_name) must be rejected, while same name across startups is allowed."""
    s1 = Startup(name="Startup A", normalized_name="startup a")
    s2 = Startup(name="Startup B", normalized_name="startup b")
    db_session.add_all([s1, s2])
    await db_session.flush()

    db_session.add(
        Founder(startup_id=s1.id, name="Rohan Mehta", normalized_name="rohan mehta")
    )
    await db_session.commit()

    # Same name in a different startup is valid
    db_session.add(
        Founder(startup_id=s2.id, name="Rohan Mehta", normalized_name="rohan mehta")
    )
    await db_session.commit()

    # Same name in the same startup violates uq_founders_startup_normalized_name
    db_session.add(
        Founder(startup_id=s1.id, name="Rohan  Mehta", normalized_name="rohan mehta")
    )
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_duplicate_founder_emails_rejected(db_session: AsyncSession) -> None:
    """Duplicate (founder_id, email) must be rejected."""
    startup = Startup(name="MailCo", normalized_name="mailco")
    db_session.add(startup)
    await db_session.flush()

    founder = Founder(
        startup_id=startup.id,
        name="Ananya Rao",
        normalized_name="ananya rao",
    )
    db_session.add(founder)
    await db_session.flush()

    db_session.add(FounderEmail(founder_id=founder.id, email="ananya@mailco.in"))
    await db_session.commit()

    db_session.add(FounderEmail(founder_id=founder.id, email="ananya@mailco.in"))
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_foreign_key_constraints_and_outreach_restrict(
    db_session: AsyncSession,
) -> None:
    """Foreign keys reject orphan rows and RESTRICT protects outreach history."""
    # Orphan founder referencing nonexistent startup_id must fail
    db_session.add(
        Founder(
            startup_id=uuid.uuid4(),
            name="Orphan Founder",
            normalized_name="orphan founder",
        )
    )
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()

    # Create full chain down to Outreach and verify RESTRICT blocks startup deletion
    startup = Startup(name="OutreachCo", normalized_name="outreachco")
    user = UserProfile(full_name="Sender", email="outreach-sender@example.com")
    db_session.add_all([startup, user])
    await db_session.flush()

    founder = Founder(
        startup_id=startup.id,
        name="Vikram Sen",
        normalized_name="vikram sen",
    )
    db_session.add(founder)
    await db_session.flush()

    draft = GeneratedEmail(
        user_profile_id=user.id,
        startup_id=startup.id,
        founder_id=founder.id,
        subject="Quick note",
        body="Body text",
    )
    db_session.add(draft)
    await db_session.flush()

    outreach = Outreach(
        user_profile_id=user.id,
        generated_email_id=draft.id,
        startup_id=startup.id,
        founder_id=founder.id,
        founder_email_id=None,
        to_email="vikram@outreachco.in",
        subject_snapshot=draft.subject,
        body_snapshot=draft.body,
    )
    db_session.add(outreach)
    await db_session.commit()

    # Attempting to delete startup with existing outreach must fail (RESTRICT)
    startup_id = startup.id
    with pytest.raises(IntegrityError):
        await db_session.execute(delete(Startup).where(Startup.id == startup_id))
    await db_session.rollback()


@pytest.mark.asyncio
async def test_duplicate_matches_prevented_including_null_founder(
    db_session: AsyncSession,
) -> None:
    """Partial unique indexes prevent duplicate matches both with and without founder_id."""
    user = UserProfile(full_name="Matcher", email="matcher@example.com")
    startup = Startup(name="MatchCo", normalized_name="matchco")
    db_session.add_all([user, startup])
    await db_session.flush()

    founder = Founder(
        startup_id=startup.id,
        name="Priya Nair",
        normalized_name="priya nair",
    )
    db_session.add(founder)
    await db_session.flush()

    user_id = user.id
    startup_id = startup.id
    founder_id = founder.id

    # 1) Match with founder_id = NULL
    db_session.add(
        Match(
            user_profile_id=user_id,
            startup_id=startup_id,
            founder_id=None,
            score=Decimal("88.50"),
        )
    )
    await db_session.commit()

    # Duplicate match with founder_id = NULL must fail
    db_session.add(
        Match(
            user_profile_id=user_id,
            startup_id=startup_id,
            founder_id=None,
            score=Decimal("90.00"),
        )
    )
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()

    # 2) Match with founder_id = founder_id
    db_session.add(
        Match(
            user_profile_id=user_id,
            startup_id=startup_id,
            founder_id=founder_id,
            score=Decimal("92.00"),
        )
    )
    await db_session.commit()

    # Duplicate match with same founder_id must fail
    db_session.add(
        Match(
            user_profile_id=user_id,
            startup_id=startup_id,
            founder_id=founder_id,
            score=Decimal("95.00"),
        )
    )
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_mx_validation_cannot_mark_mailbox_verified(
    db_session: AsyncSession,
) -> None:
    """Check constraint rejects domain_mx_valid combined with mailbox_verified=True."""
    startup = Startup(name="DnsCheckCo", normalized_name="dnscheckco")
    db_session.add(startup)
    await db_session.flush()

    founder = Founder(
        startup_id=startup.id,
        name="Arjun Verma",
        normalized_name="arjun verma",
    )
    db_session.add(founder)
    await db_session.flush()

    db_session.add(
        FounderEmail(
            founder_id=founder.id,
            email="arjun@dnscheckco.in",
            verification_status="domain_mx_valid",
            domain_mx_checked=True,
            has_mx_records=True,
            mailbox_verified=True,
        )
    )
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()
