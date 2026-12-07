"""API tests for CSV import, deduplication, empty emails, and row-level transactions."""

import pytest
from httpx import AsyncClient

CSV_HEADER = (
    "startup_name,batch,company_linkedin_url,website,industry,description,"
    "location,founder_name,designation,founder_linkedin_url,source_url,email\n"
)


@pytest.mark.asyncio
async def test_csv_import_multi_founder_empty_email_and_idempotency(
    client: AsyncClient,
) -> None:
    """Import multiple founders for one startup, skip empty emails, and stay idempotent on repeat."""
    csv_body = CSV_HEADER + (
        "Meesho,YC S16,https://www.linkedin.com/company/meesho/,https://www.meesho.com,"
        "E-commerce,Social commerce platform,Bengaluru,Vidit Aatrey,CEO & Co-Founder,"
        "https://www.linkedin.com/in/viditaatrey/,https://meesho.com/about,Vidit@Meesho.com\n"
        "Meesho,YC S16,https://www.linkedin.com/company/meesho/,https://meesho.com,"
        "E-commerce,Social commerce platform,Bengaluru,Sanjeev Barnwal,CTO & Co-Founder,"
        "https://www.linkedin.com/in/sanjeevbarnwal/,https://meesho.com/team,\n"
        "Meesho,YC S16,https://www.linkedin.com/company/meesho/,https://meesho.com,"
        "E-commerce,Social commerce platform,Bengaluru,Vidit Aatrey,CEO & Co-Founder,"
        "https://www.linkedin.com/in/viditaatrey/?trk=dup,https://meesho.com/press,vidit@meesho.com\n"
    )

    first_resp = await client.post(
        "/api/startups/import",
        files={"file": ("seed.csv", csv_body.encode("utf-8"), "text/csv")},
    )
    assert first_resp.status_code == 200
    summary1 = first_resp.json()
    assert summary1["total_rows_processed"] == 3
    assert summary1["startups_created"] == 1
    assert summary1["startups_reused"] == 2
    assert summary1["founders_created"] == 2
    assert summary1["founders_reused"] == 1
    assert summary1["emails_created"] == 1
    assert summary1["duplicate_emails_skipped"] == 1
    assert summary1["failed_rows"] == []

    # Verify startup metadata, pending research_status, and 2 founders
    startups = (await client.get("/api/startups?search=Meesho")).json()
    assert startups["total"] == 1
    startup_id = startups["items"][0]["id"]
    detail = (await client.get(f"/api/startups/{startup_id}")).json()
    assert detail["batch"] == "YC S16"
    assert detail["research_status"] == "pending"
    assert detail["company_linkedin_url"] == "https://www.linkedin.com/company/meesho/"
    assert detail["normalized_company_linkedin_url"] == "linkedin.com/company/meesho"
    assert "https://meesho.com/about" in detail["source_urls"]
    assert len(detail["founders"]) == 2
    assert all(f["research_status"] == "pending" for f in detail["founders"])

    # Sanjeev had an empty email field, so 0 email records should exist for him
    sanjeev = next(f for f in detail["founders"] if f["name"] == "Sanjeev Barnwal")
    sanjeev_emails = (await client.get(f"/api/founders/{sanjeev['id']}/emails")).json()
    assert sanjeev_emails == []

    # Repeat exact same CSV import -> completely idempotent (0 created, all reused/skipped)
    second_resp = await client.post(
        "/api/startups/import",
        files={"file": ("seed.csv", csv_body.encode("utf-8"), "text/csv")},
    )
    assert second_resp.status_code == 200
    summary2 = second_resp.json()
    assert summary2["total_rows_processed"] == 3
    assert summary2["startups_created"] == 0
    assert summary2["startups_reused"] == 3
    assert summary2["founders_created"] == 0
    assert summary2["founders_reused"] == 3
    assert summary2["emails_created"] == 0
    assert summary2["duplicate_emails_skipped"] == 2
    assert summary2["failed_rows"] == []


@pytest.mark.asyncio
async def test_csv_import_row_level_transaction_isolation(client: AsyncClient) -> None:
    """A failed row rolls back only its savepoint and does not corrupt or block valid rows."""
    csv_body = CSV_HEADER + (
        # Row 2: Valid startup + founder
        "BrowserStack,,https://www.linkedin.com/company/browserstack/,https://browserstack.com,"
        "Developer Tools,App & browser testing,Mumbai,Ritesh Arora,CEO,"
        "https://www.linkedin.com/in/ritesharora/,https://browserstack.com/about,ritesh@browserstack.com\n"
        # Row 3: Invalid email syntax -> fails validation before DB write
        "InvalidEmailCo,,,https://invalidemail.in,SaaS,,Pune,John Doe,CTO,,,not-an-email\n"
        # Row 4: Cross-startup LinkedIn collision (Ritesh's LinkedIn used under a NEW startup)
        # Must roll back the entire Row 4 savepoint so 'CollisionCo' is NOT left partially inserted!
        "CollisionCo,,,https://collision.in,SaaS,,Delhi,Ritesh Duplicate,CEO,"
        "https://www.linkedin.com/in/ritesharora/,,\n"
        # Row 5: Valid startup + founder after failed rows
        "Postman,,,https://www.postman.com,Developer Tools,API platform,Bengaluru,"
        "Abhinav Asthana,CEO,https://www.linkedin.com/in/abhinavasthana/,,\n"
    )

    resp = await client.post(
        "/api/startups/import",
        files={"file": ("mixed.csv", csv_body.encode("utf-8"), "text/csv")},
    )
    assert resp.status_code == 200
    summary = resp.json()
    assert summary["transaction_mode"] == "row_level_savepoints"
    assert summary["total_rows_processed"] == 4
    assert summary["startups_created"] == 2
    assert summary["founders_created"] == 2
    assert summary["emails_created"] == 1
    assert len(summary["failed_rows"]) == 2
    assert [row["row_number"] for row in summary["failed_rows"]] == [3, 4]

    # Verify CollisionCo was rolled back cleanly (no orphan startup persisted)
    collision_check = (await client.get("/api/startups?search=CollisionCo")).json()
    assert collision_check["total"] == 0

    # Verify valid rows before and after the failed rows persisted intact
    all_startups = (await client.get("/api/startups")).json()
    assert all_startups["total"] == 2
    assert {item["name"] for item in all_startups["items"]} == {
        "BrowserStack",
        "Postman",
    }
