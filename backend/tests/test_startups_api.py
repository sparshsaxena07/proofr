"""API tests for Startup CRUD, search, pagination, Swagger docs, and safe deletion."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Founder, GeneratedEmail, Outreach, Startup, UserProfile


@pytest.mark.asyncio
async def test_create_and_get_startup(client: AsyncClient) -> None:
    """POST /api/startups creates a normalized startup and GET returns it with founders."""
    payload = {
        "name": "  Razorpay  Software ",
        "website": "https://www.razorpay.com/",
        "industry": "Fintech",
        "description": "Payments infrastructure for Indian businesses.",
        "location": "Bengaluru",
        "batch": "W15",
        "source_urls": ["https://razorpay.com/about"],
        "research_status": "pending",
    }
    create_resp = await client.post("/api/startups", json=payload)
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["name"] == "Razorpay Software"
    assert created["normalized_name"] == "razorpay software"
    assert created["normalized_domain"] == "razorpay.com"
    assert created["batch"] == "W15"
    assert created["research_status"] == "pending"

    get_resp = await client.get(f"/api/startups/{created['id']}")
    assert get_resp.status_code == 200
    detail = get_resp.json()
    assert detail["id"] == created["id"]
    assert detail["founders"] == []

    missing_resp = await client.get(f"/api/startups/{uuid.uuid4()}")
    assert missing_resp.status_code == 404


@pytest.mark.asyncio
async def test_prevent_duplicate_startup(client: AsyncClient) -> None:
    """Duplicate startup normalized_name or normalized_domain returns 409 Conflict."""
    first = await client.post(
        "/api/startups",
        json={
            "name": "Zepto",
            "website": "https://www.zeptonow.com",
            "location": "Mumbai",
        },
    )
    assert first.status_code == 201

    dup_name = await client.post(
        "/api/startups",
        json={"name": "  zepto ", "location": "Mumbai"},
    )
    assert dup_name.status_code == 409
    assert dup_name.json()["error"]["code"] == "duplicate_startup"

    dup_domain = await client.post(
        "/api/startups",
        json={"name": "Zepto Commerce", "website": "https://zeptonow.com/about"},
    )
    assert dup_domain.status_code == 409
    assert dup_domain.json()["error"]["code"] == "duplicate_startup"


@pytest.mark.asyncio
async def test_startup_search_filters_and_pagination(client: AsyncClient) -> None:
    """GET /api/startups supports page, limit, search, industry, location, batch, and status."""
    samples = [
        {
            "name": "Khatabook",
            "industry": "Fintech",
            "location": "Bengaluru",
            "batch": "Surge 02",
            "research_status": "completed",
        },
        {
            "name": "Khatabook Payments",
            "industry": "Fintech",
            "location": "Mumbai",
            "batch": "Surge 03",
            "research_status": "pending",
        },
        {
            "name": "Postman",
            "industry": "Developer Tools",
            "location": "Bengaluru",
            "batch": None,
            "research_status": "in_progress",
        },
    ]
    for sample in samples:
        resp = await client.post("/api/startups", json=sample)
        assert resp.status_code == 201

    page1 = await client.get("/api/startups?page=1&limit=2")
    assert page1.status_code == 200
    body1 = page1.json()
    assert body1["total"] == 3
    assert body1["page"] == 1
    assert body1["limit"] == 2
    assert body1["pages"] == 2
    assert len(body1["items"]) == 2

    page2 = await client.get("/api/startups?page=2&limit=2")
    assert page2.status_code == 200
    assert len(page2.json()["items"]) == 1

    filtered = await client.get(
        "/api/startups?search=khata&industry=fintech&location=bengaluru&batch=Surge%2002&research_status=completed"
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["name"] == "Khatabook"


@pytest.mark.asyncio
async def test_patch_and_safe_delete_startup(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """PATCH updates normalized fields and detects conflicts; DELETE protects outreach history."""
    s1 = (
        await client.post(
            "/api/startups",
            json={"name": "Groww", "website": "https://groww.in"},
        )
    ).json()
    s2 = (
        await client.post(
            "/api/startups",
            json={"name": "CRED", "website": "https://cred.club"},
        )
    ).json()

    # PATCH updates normalized_name and normalized_domain
    patched = await client.patch(
        f"/api/startups/{s1['id']}",
        json={
            "name": "Groww Invest",
            "website": "https://www.groww.in/stocks",
            "batch": "YC S18",
            "research_status": "completed",
        },
    )
    assert patched.status_code == 200
    assert patched.json()["normalized_name"] == "groww invest"
    assert patched.json()["normalized_domain"] == "groww.in"
    assert patched.json()["batch"] == "YC S18"

    # PATCH conflict returns 409
    conflict = await client.patch(
        f"/api/startups/{s1['id']}",
        json={"name": "cred"},
    )
    assert conflict.status_code == 409

    # DELETE startup with no outreach succeeds
    del_ok = await client.delete(f"/api/startups/{s2['id']}")
    assert del_ok.status_code == 204
    assert (await client.get(f"/api/startups/{s2['id']}")).status_code == 404

    # Attach outreach history to s1 and verify DELETE returns 409 without destroying outreach
    s1_uuid = uuid.UUID(s1["id"])
    user = UserProfile(full_name="Sender", email="sender@example.com")
    founder = Founder(
        startup_id=s1_uuid,
        name="Lalit Keshre",
        normalized_name="lalit keshre",
    )
    db_session.add_all([user, founder])
    await db_session.flush()

    draft = GeneratedEmail(
        user_profile_id=user.id,
        startup_id=s1_uuid,
        founder_id=founder.id,
        subject="Hello",
        body="Body",
    )
    db_session.add(draft)
    await db_session.flush()

    db_session.add(
        Outreach(
            user_profile_id=user.id,
            generated_email_id=draft.id,
            startup_id=s1_uuid,
            founder_id=founder.id,
            to_email="lalit@groww.in",
            subject_snapshot="Hello",
            body_snapshot="Body",
        )
    )
    await db_session.commit()

    protected_del = await client.delete(f"/api/startups/{s1['id']}")
    assert protected_del.status_code == 409
    assert protected_del.json()["error"]["code"] == "outreach_history_protected"
    assert (await client.get(f"/api/startups/{s1['id']}")).status_code == 200


@pytest.mark.asyncio
async def test_swagger_openapi_includes_all_endpoints(client: AsyncClient) -> None:
    """Verify /docs and /openapi.json expose all startup, founder, and health routes."""
    docs_resp = await client.get("/docs")
    assert docs_resp.status_code == 200

    schema = (await client.get("/openapi.json")).json()
    paths = set(schema["paths"].keys())
    expected_paths = {
        "/health",
        "/api/startups",
        "/api/startups/{startup_id}",
        "/api/startups/import",
        "/api/founders",
        "/api/founders/{founder_id}",
        "/api/founders/{founder_id}/emails",
        "/api/founders/{founder_id}/emails/{email_id}",
        "/api/dashboard/summary",
    }
    assert expected_paths.issubset(paths)
