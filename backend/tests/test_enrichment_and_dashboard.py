"""Tests for research workflow, enrichment, email verification, missing fields, and dashboard summary."""

import pytest
from httpx import AsyncClient

CSV_HEADER = (
    "startup_name,batch,company_linkedin_url,website,industry,description,"
    "location,founder_name,designation,founder_linkedin_url,source_url,email\n"
)


@pytest.mark.asyncio
async def test_enrichment_research_workflow_and_missing_fields(
    client: AsyncClient,
) -> None:
    """Verify startup/founder manual enrichment, research_status transitions, and missing-field reporting."""
    # Import minimal seed records (startup name, batch, company LinkedIn, founder name only)
    csv_body = CSV_HEADER + (
        "AlphaPay,YC W24,https://www.linkedin.com/company/alphapay/,,,,"
        ",Aarav Mehta,,,,\n"
        "AlphaPay,YC W24,https://www.linkedin.com/company/alphapay/,,,,"
        ",Diya Kapoor,,,,\n"
    )
    imp = await client.post(
        "/api/startups/import",
        files={"file": ("seed.csv", csv_body.encode("utf-8"), "text/csv")},
    )
    assert imp.status_code == 200
    assert imp.json()["startups_created"] == 1
    assert imp.json()["founders_created"] == 2

    startup = (await client.get("/api/startups?search=AlphaPay")).json()["items"][0]
    assert startup["research_status"] == "pending"
    assert startup["batch"] == "YC W24"
    assert startup["company_linkedin_url"] == "https://www.linkedin.com/company/alphapay/"
    assert "website" in startup["missing_fields"]
    assert "industry" in startup["missing_fields"]
    assert "description" in startup["missing_fields"]
    assert startup["completeness_score"] < 100.0

    # Enrich startup and move research_status through in_progress -> completed
    enrich_startup = await client.patch(
        f"/api/startups/{startup['id']}",
        json={
            "website": "https://alphapay.in",
            "industry": "Fintech",
            "description": "B2B treasury platform for Indian SMBs.",
            "location": "Bengaluru",
            "source_urls": ["https://alphapay.in/about"],
            "research_status": "in_progress",
        },
    )
    assert enrich_startup.status_code == 200
    assert enrich_startup.json()["research_status"] == "in_progress"
    assert enrich_startup.json()["missing_fields"] == []
    assert enrich_startup.json()["completeness_score"] == 100.0

    complete_startup = await client.patch(
        f"/api/startups/{startup['id']}",
        json={"research_status": "completed"},
    )
    assert complete_startup.status_code == 200
    assert complete_startup.json()["research_status"] == "completed"

    # Check founder missing fields before enrichment
    founders = (
        await client.get(f"/api/founders?startup_id={startup['id']}")
    ).json()["items"]
    aarav = next(f for f in founders if f["name"] == "Aarav Mehta")
    diya = next(f for f in founders if f["name"] == "Diya Kapoor")
    assert "designation" in aarav["missing_fields"]
    assert "linkedin_url" in aarav["missing_fields"]
    assert "bio" in aarav["missing_fields"]

    aarav_detail_before = (await client.get(f"/api/founders/{aarav['id']}")).json()
    assert "emails" in aarav_detail_before["missing_fields"]

    # Enrich Aarav manually
    enrich_founder = await client.patch(
        f"/api/founders/{aarav['id']}",
        json={
            "designation": "Co-Founder & CEO",
            "linkedin_url": "https://www.linkedin.com/in/aaravmehta/",
            "bio": "Previously built payment rails in Bengaluru.",
            "education": [{"institution": "IIT Bombay", "degree": "B.Tech"}],
            "experience": [{"company": "FinCorp", "role": "PM"}],
            "skills": ["Payments", "B2B SaaS"],
            "source_urls": ["https://alphapay.in/team"],
            "research_status": "completed",
        },
    )
    assert enrich_founder.status_code == 200
    assert enrich_founder.json()["research_status"] == "completed"
    assert enrich_founder.json()["missing_fields"] == []
    assert enrich_founder.json()["completeness_score"] == 100.0

    # Mark Diya as needs_review
    review_founder = await client.patch(
        f"/api/founders/{diya['id']}",
        json={"research_status": "needs_review"},
    )
    assert review_founder.status_code == 200
    assert review_founder.json()["research_status"] == "needs_review"


@pytest.mark.asyncio
async def test_manual_email_creation_and_mx_vs_mailbox_verification(
    client: AsyncClient,
) -> None:
    """Manual email management tracks discovery separately and never treats MX as mailbox proof."""
    startup = (
        await client.post(
            "/api/startups",
            json={"name": "PayGrid", "website": "https://paygrid.in"},
        )
    ).json()
    founder = (
        await client.post(
            "/api/founders",
            json={"startup_id": startup["id"], "name": "Rhea Sen"},
        )
    ).json()

    # Add email manually
    add_resp = await client.post(
        f"/api/founders/{founder['id']}/emails",
        json={
            "email": "Rhea@PayGrid.in",
            "discovery_method": "company_website",
            "discovery_source_url": "https://paygrid.in/contact",
            "verification_status": "unverified",
        },
    )
    assert add_resp.status_code == 201
    email_rec = add_resp.json()
    assert email_rec["email"] == "rhea@paygrid.in"
    assert email_rec["discovery"]["method"] == "company_website"
    assert email_rec["discovery"]["discovered_at"] is not None
    assert email_rec["verification"]["status"] == "unverified"

    # Duplicate email on same founder rejected
    dup_resp = await client.post(
        f"/api/founders/{founder['id']}/emails",
        json={"email": "rhea@paygrid.in"},
    )
    assert dup_resp.status_code == 409

    # Reject MX validation combined with mailbox_verified=True
    invalid_mx_resp = await client.patch(
        f"/api/founders/{founder['id']}/emails/{email_rec['id']}",
        json={
            "verification_status": "domain_mx_valid",
            "domain_mx_checked": True,
            "has_mx_records": True,
            "mailbox_verified": True,
        },
    )
    assert invalid_mx_resp.status_code == 422

    # Valid MX check leaves mailbox_verified=False
    mx_ok_resp = await client.patch(
        f"/api/founders/{founder['id']}/emails/{email_rec['id']}",
        json={
            "verification_status": "domain_mx_valid",
            "domain_mx_checked": True,
            "has_mx_records": True,
            "verification_notes": "MX records exist for paygrid.in; mailbox not probed.",
        },
    )
    assert mx_ok_resp.status_code == 200
    assert mx_ok_resp.json()["verification"]["status"] == "domain_mx_valid"
    assert mx_ok_resp.json()["verification"]["has_mx_records"] is True
    assert mx_ok_resp.json()["verification"]["mailbox_verified"] is False
    assert mx_ok_resp.json()["verification"]["verified_at"] is not None

    # Actual mailbox verification update
    mailbox_ok = await client.patch(
        f"/api/founders/{founder['id']}/emails/{email_rec['id']}",
        json={
            "verification_status": "mailbox_verified",
            "mailbox_verified": True,
            "is_catch_all": False,
            "verification_notes": "Confirmed via direct reply.",
        },
    )
    assert mailbox_ok.status_code == 200
    assert mailbox_ok.json()["verification"]["status"] == "mailbox_verified"
    assert mailbox_ok.json()["verification"]["mailbox_verified"] is True


@pytest.mark.asyncio
async def test_dashboard_summary_counts(client: AsyncClient) -> None:
    """GET /api/dashboard/summary accurately counts research statuses, emails, and missing fields."""
    # Empty state
    empty_summary = (await client.get("/api/dashboard/summary")).json()
    assert empty_summary["total_startups"] == 0
    assert empty_summary["total_founders"] == 0
    assert empty_summary["total_founder_emails"] == 0
    assert empty_summary["research_completion_rate"] == 0.0

    # Create 2 startups (1 completed, 1 needs_review missing website/linkedin/description)
    s1 = (
        await client.post(
            "/api/startups",
            json={
                "name": "CompletedCo",
                "website": "https://completed.in",
                "company_linkedin_url": "https://www.linkedin.com/company/completedco/",
                "description": "Full profile.",
                "research_status": "completed",
            },
        )
    ).json()
    s2 = (
        await client.post(
            "/api/startups",
            json={
                "name": "ReviewCo",
                "research_status": "needs_review",
            },
        )
    ).json()

    # Create 3 founders: 1 completed with mailbox_verified email,
    # 1 pending with domain_mx_valid email (must count as unverified!),
    # 1 needs_review with no email.
    f1 = (
        await client.post(
            "/api/founders",
            json={
                "startup_id": s1["id"],
                "name": "Founder One",
                "designation": "CEO",
                "linkedin_url": "https://www.linkedin.com/in/founderone/",
                "research_status": "completed",
                "emails": [
                    {
                        "email": "one@completed.in",
                        "verification_status": "mailbox_verified",
                        "mailbox_verified": True,
                    }
                ],
            },
        )
    ).json()
    await client.post(
        "/api/founders",
        json={
            "startup_id": s2["id"],
            "name": "Founder Two",
            "research_status": "pending",
            "emails": [
                {
                    "email": "two@review.in",
                    "verification_status": "domain_mx_valid",
                    "domain_mx_checked": True,
                    "has_mx_records": True,
                    "mailbox_verified": False,
                }
            ],
        },
    )
    await client.post(
        "/api/founders",
        json={
            "startup_id": s2["id"],
            "name": "Founder Three",
            "research_status": "needs_review",
        },
    )

    assert f1["id"] is not None

    summary = (await client.get("/api/dashboard/summary")).json()
    assert summary["total_startups"] == 2
    assert summary["total_founders"] == 3
    assert summary["total_founder_emails"] == 2

    assert summary["startups_pending_research"] == 0
    assert summary["startups_completed"] == 1
    assert summary["startups_needs_review"] == 1

    assert summary["founders_pending_research"] == 1
    assert summary["founders_completed"] == 1
    assert summary["founders_needs_review"] == 1

    # MX-only email must NOT be counted as verified
    assert summary["emails_verified"] == 1
    assert summary["emails_unverified"] == 1
    assert summary["emails_domain_mx_checked"] == 1

    assert summary["records_needing_review"] == 2
    # 2 completed (1 startup + 1 founder) out of 5 total records = 40.0%
    assert summary["research_completion_rate"] == 40.0

    missing = summary["missing_data_summary"]
    assert missing["startups_missing_website"] == 1
    assert missing["startups_missing_linkedin"] == 1
    assert missing["startups_missing_description"] == 1
    assert missing["founders_missing_linkedin"] == 2
    assert missing["founders_missing_designation"] == 2
    assert missing["founders_without_emails"] == 1
