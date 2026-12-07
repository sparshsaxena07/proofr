"""Focused tests for the hybrid matching engine and discovery APIs."""

import uuid

import pytest
from httpx import AsyncClient

from app.core.config import get_settings
from app.services.semantic_matcher import semantic_matcher


async def _seed_profile_and_startups(client: AsyncClient) -> dict[str, object]:
    profile_resp = await client.post(
        "/api/profile",
        json={
            "full_name": "Ananya Deshmukh",
            "email": "ananya.match@example.com",
            "headline": "Backend & Fintech Engineer",
            "bio": "Building payment APIs and developer tools.",
            "education": [
                {
                    "institution": "IIT Bombay",
                    "degree": "B.Tech Computer Science",
                    "graduation_year": "2022",
                }
            ],
            "experience": [
                {
                    "company": "Razorpay",
                    "role": "Backend Engineer",
                    "duration": "2022 - 2024",
                    "description": "Built FastAPI settlement APIs.",
                }
            ],
            "skills": ["Python", "FastAPI", "PostgreSQL", "React"],
            "projects": [
                {
                    "name": "PayTrace",
                    "description": "Real-time payment ledger and reconciliation API",
                    "technologies": ["Python", "FastAPI", "PostgreSQL"],
                }
            ],
            "interests": ["Fintech", "Developer Tools"],
            "career_goals": "Join an early-stage fintech startup in Bengaluru as a founding engineer.",
            "target_industries": ["Fintech", "Developer Tools"],
            "target_roles": ["Founding Engineer", "Backend Engineer"],
            "target_locations": ["Bengaluru"],
        },
    )
    assert profile_resp.status_code == 201

    # Strong match startup with 2 founders
    s1 = (
        await client.post(
            "/api/startups",
            json={
                "name": "LedgerFlow",
                "website": "https://ledgerflow.in",
                "industry": "Fintech",
                "description": "Automated payment reconciliation and Python FastAPI settlement APIs.",
                "location": "Bengaluru",
                "batch": "YC W24",
                "research_status": "completed",
            },
        )
    ).json()

    f1 = (
        await client.post(
            "/api/founders",
            json={
                "startup_id": s1["id"],
                "name": "Kabir Nair",
                "designation": "CEO & Co-Founder",
                "bio": "Previously built payment infrastructure with Python and PostgreSQL.",
                "education": [{"institution": "IIT Bombay", "degree": "B.Tech"}],
                "experience": [{"company": "FinCore", "role": "Engineering Lead"}],
                "skills": ["Python", "FastAPI", "PostgreSQL"],
                "research_status": "completed",
            },
        )
    ).json()

    f2 = (
        await client.post(
            "/api/founders",
            json={
                "startup_id": s1["id"],
                "name": "Meera Iyer",
                "designation": "CTO & Co-Founder",
                "skills": ["React"],
                "research_status": "pending",
            },
        )
    ).json()

    # Low-alignment / sparse startup with NO founders (tests founder_id = NULL)
    s2 = (
        await client.post(
            "/api/startups",
            json={
                "name": "FarmFresh Co",
                "industry": "AgriTech",
                "location": "Jaipur",
                "batch": "Local 01",
                "research_status": "pending",
            },
        )
    ).json()

    return {"s1": s1, "s2": s2, "f1": f1, "f2": f2}


@pytest.mark.asyncio
async def test_run_matches_requires_profile(client: AsyncClient) -> None:
    """POST /api/matches/run returns 404 when no user profile is saved."""
    resp = await client.post("/api/matches/run")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_hybrid_matching_ranking_explainability_and_idempotency(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Matching ranks relevant founders higher, explains matches factually, and is idempotent."""
    monkeypatch.setenv("ENABLE_SEMANTIC_MATCHING", "false")
    get_settings.cache_clear()
    semantic_matcher.reset_for_testing()

    seeded = await _seed_profile_and_startups(client)

    run_resp = await client.post("/api/matches/run")
    assert run_resp.status_code == 200
    run_summary = run_resp.json()
    assert run_summary["matches_created"] == 3  # f1, f2, and s2 (founder_id=NULL)
    assert run_summary["matches_updated"] == 0
    assert run_summary["total_matches_evaluated"] == 3
    assert run_summary["semantic_used"] is False
    assert run_summary["total_startups"] == 2
    assert run_summary["total_founders"] == 2

    list_resp = await client.get("/api/matches?sort_by=score&sort_order=desc")
    assert list_resp.status_code == 200
    body = list_resp.json()
    assert body["total"] == 3
    assert body["summary"]["total_available_startups"] == 2
    assert body["summary"]["total_available_founders"] == 2
    assert body["summary"]["total_generated_matches"] == 3

    items = body["items"]
    assert items[0]["founder"]["id"] == seeded["f1"]["id"]
    assert items[0]["score"] > items[2]["score"]
    assert items[2]["founder"] is None
    assert items[2]["startup"]["id"] == seeded["s2"]["id"]

    # Sparse startup s2 must not receive a high score and must flag insufficient evidence
    assert items[2]["score"] < 30.0
    assert items[2]["score_breakdown"]["insufficient_evidence"] is True

    # Genuine shared institution (IIT Bombay) detected for f1, never fabricated for f2
    assert "IIT Bombay" in items[0]["score_breakdown"]["shared_institutions"]
    assert items[1]["score_breakdown"]["shared_institutions"] == []
    assert "Python" in items[0]["score_breakdown"]["matched_skills"]

    # Save match 0 and dismiss match 2
    m0_id = items[0]["id"]
    m2_id = items[2]["id"]
    save_resp = await client.patch(f"/api/matches/{m0_id}", json={"status": "saved"})
    assert save_resp.status_code == 200
    assert save_resp.json()["status"] == "saved"

    dismiss_resp = await client.patch(
        f"/api/matches/{m2_id}", json={"status": "dismissed"}
    )
    assert dismiss_resp.status_code == 200

    # Re-run matching -> 0 created, 3 updated, and saved/dismissed statuses preserved
    rerun = await client.post("/api/matches/run")
    assert rerun.status_code == 200
    assert rerun.json()["matches_created"] == 0
    assert rerun.json()["matches_updated"] == 3

    m0_after = (await client.get(f"/api/matches/{m0_id}")).json()
    assert m0_after["status"] == "saved"

    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_matches_filtering_pagination_and_semantic_fallback(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify discovery filters, pagination, and bounded semantic blend when mocked."""
    monkeypatch.setattr(
        semantic_matcher,
        "compute_similarity_scores",
        lambda _q, cands: [80.0 for _ in cands],
    )

    seeded = await _seed_profile_and_startups(client)
    assert seeded["f1"]["id"] is not None

    run_resp = await client.post("/api/matches/run")
    assert run_resp.status_code == 200
    assert run_resp.json()["semantic_used"] is True

    # Filter by industry + founder_name + research_status
    filtered = await client.get(
        "/api/matches?industry=Fintech&founder_name=Kabir&research_status=completed&min_score=40"
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["founder"]["name"] == "Kabir Nair"

    # Filter by batch & location
    batch_filtered = await client.get("/api/matches?batch=YC%20W24&location=Bengaluru")
    assert batch_filtered.status_code == 200
    assert batch_filtered.json()["total"] == 2

    # Pagination
    page1 = await client.get("/api/matches?page=1&limit=2")
    assert page1.status_code == 200
    assert len(page1.json()["items"]) == 2
    assert page1.json()["pages"] == 2

    # Nonexistent match ID returns 404
    missing = await client.get(f"/api/matches/{uuid.uuid4()}")
    assert missing.status_code == 404
