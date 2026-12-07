"""API tests for Founder CRUD, email retrieval, filtering, and outreach protection."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import GeneratedEmail, Outreach, UserProfile


async def _create_startup(client: AsyncClient, name: str = "Razorpay") -> str:
    resp = await client.post(
        "/api/startups",
        json={"name": name, "website": f"https://{name.lower().replace(' ', '')}.com"},
    )
    assert resp.status_code == 201
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_create_and_get_founder_with_emails(client: AsyncClient) -> None:
    """POST /api/founders normalizes fields and GET returns startup summary and emails."""
    startup_id = await _create_startup(client, "Razorpay")

    resp = await client.post(
        "/api/founders",
        json={
            "startup_id": startup_id,
            "name": "  Harshil   Mathur ",
            "designation": "CEO & Co-Founder",
            "linkedin_url": "https://www.linkedin.com/in/harshilmathur/?trk=org",
            "source_urls": ["https://razorpay.com/about"],
            "emails": [
                {
                    "email": "Harshil@Razorpay.com",
                    "discovery_method": "manual_research",
                    "discovery_source_url": "https://razorpay.com/about",
                }
            ],
        },
    )
    assert resp.status_code == 201
    created = resp.json()
    assert created["name"] == "Harshil Mathur"
    assert created["normalized_name"] == "harshil mathur"
    assert created["normalized_linkedin_url"] == "linkedin.com/in/harshilmathur"
    assert created["startup"]["id"] == startup_id
    assert created["startup"]["name"] == "Razorpay"
    assert len(created["emails"]) == 1
    assert created["emails"][0]["email"] == "harshil@razorpay.com"
    assert created["emails"][0]["discovery"]["method"] == "manual_research"
    assert created["emails"][0]["verification"]["status"] == "unverified"

    get_resp = await client.get(f"/api/founders/{created['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == created["id"]

    emails_resp = await client.get(f"/api/founders/{created['id']}/emails")
    assert emails_resp.status_code == 200
    assert len(emails_resp.json()) == 1


@pytest.mark.asyncio
async def test_founder_invalid_startup_id_and_duplicates(client: AsyncClient) -> None:
    """Creating a founder with missing startup_id returns 404; duplicates return 409."""
    missing_startup = await client.post(
        "/api/founders",
        json={"startup_id": str(uuid.uuid4()), "name": "Jane Doe"},
    )
    assert missing_startup.status_code == 404

    s1_id = await _create_startup(client, "Zerodha")
    s2_id = await _create_startup(client, "Rainmatter")

    first = await client.post(
        "/api/founders",
        json={
            "startup_id": s1_id,
            "name": "Nithin Kamath",
            "linkedin_url": "https://www.linkedin.com/in/nithinkamath/",
        },
    )
    assert first.status_code == 201

    dup_name = await client.post(
        "/api/founders",
        json={"startup_id": s1_id, "name": "nithin kamath"},
    )
    assert dup_name.status_code == 409
    assert dup_name.json()["error"]["code"] == "duplicate_founder"

    dup_linkedin = await client.post(
        "/api/founders",
        json={
            "startup_id": s2_id,
            "name": "Nithin K",
            "linkedin_url": "https://linkedin.com/in/nithinkamath?ref=test",
        },
    )
    assert dup_linkedin.status_code == 409


@pytest.mark.asyncio
async def test_founder_search_pagination_patch_and_safe_delete(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """GET /api/founders filters/paginates; PATCH updates; DELETE protects outreach history."""
    startup_id = await _create_startup(client, "Swiggy")

    f1 = (
        await client.post(
            "/api/founders",
            json={
                "startup_id": startup_id,
                "name": "Sriharsha Majety",
                "designation": "CEO",
                "research_status": "completed",
            },
        )
    ).json()
    f2 = (
        await client.post(
            "/api/founders",
            json={
                "startup_id": startup_id,
                "name": "Nandan Reddy",
                "designation": "Co-Founder",
                "research_status": "pending",
            },
        )
    ).json()

    page1 = await client.get(f"/api/founders?startup_id={startup_id}&page=1&limit=1")
    assert page1.status_code == 200
    assert page1.json()["total"] == 2
    assert page1.json()["pages"] == 2

    filtered = await client.get(
        f"/api/founders?startup_id={startup_id}&search=harsha&designation=ceo&research_status=completed"
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["id"] == f1["id"]

    patched = await client.patch(
        f"/api/founders/{f2['id']}",
        json={"designation": "Head of Innovation", "research_status": "in_progress"},
    )
    assert patched.status_code == 200
    assert patched.json()["designation"] == "Head of Innovation"
    assert patched.json()["research_status"] == "in_progress"

    # Delete founder with no outreach succeeds
    del_ok = await client.delete(f"/api/founders/{f2['id']}")
    assert del_ok.status_code == 204
    assert (await client.get(f"/api/founders/{f2['id']}/emails")).status_code == 404

    # Attach outreach to f1 and verify DELETE returns 409
    s_uuid = uuid.UUID(startup_id)
    f1_uuid = uuid.UUID(f1["id"])
    user = UserProfile(full_name="Sender", email="founder-test-sender@example.com")
    db_session.add(user)
    await db_session.flush()

    draft = GeneratedEmail(
        user_profile_id=user.id,
        startup_id=s_uuid,
        founder_id=f1_uuid,
        subject="Hi",
        body="Body",
    )
    db_session.add(draft)
    await db_session.flush()

    db_session.add(
        Outreach(
            user_profile_id=user.id,
            generated_email_id=draft.id,
            startup_id=s_uuid,
            founder_id=f1_uuid,
            to_email="harsha@swiggy.com",
            subject_snapshot="Hi",
            body_snapshot="Body",
        )
    )
    await db_session.commit()

    protected_del = await client.delete(f"/api/founders/{f1['id']}")
    assert protected_del.status_code == 409
    assert protected_del.json()["error"]["code"] == "outreach_history_protected"
