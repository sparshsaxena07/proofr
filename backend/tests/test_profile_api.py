"""API tests for user profile CRUD, secure PDF resume upload, and PyMuPDF extraction."""

from pathlib import Path

import pymupdf
import pytest
from httpx import AsyncClient

from app.core.config import get_settings


def _build_pdf_bytes(lines: list[str], *, password: str | None = None) -> bytes:
    """Create a real PDF document in memory using PyMuPDF for testing."""
    doc = pymupdf.open()
    page = doc.new_page()
    y = 50
    for line in lines:
        page.insert_text((50, y), line, fontsize=10)
        y += 14
        if y > 780:
            page = doc.new_page()
            y = 50
    if password:
        raw = doc.tobytes(
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            owner_pw=password,
            user_pw=password,
        )
    else:
        raw = doc.tobytes()
    doc.close()
    return raw


@pytest.fixture(autouse=True)
def isolated_upload_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Route uploaded test PDFs into pytest's temporary directory."""
    monkeypatch.setenv("RESUME_UPLOAD_DIR", str(tmp_path / "resumes"))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_profile_create_retrieve_and_update(client: AsyncClient) -> None:
    """GET returns 404 before creation; POST creates; GET/PATCH retrieve and update."""
    initial = await client.get("/api/profile")
    assert initial.status_code == 404

    payload = {
        "full_name": "Riya Kulkarni",
        "email": "Riya.Kulkarni@example.com",
        "headline": "Backend & AI Engineer",
        "bio": "Building developer tools and distributed systems.",
        "education": [
            {
                "institution": "IIT Madras",
                "degree": "B.Tech Computer Science",
                "graduation_year": "2023",
            }
        ],
        "experience": [
            {
                "company": "FinStack",
                "role": "Software Engineer",
                "duration": "2023 - Present",
                "description": "Built FastAPI microservices.",
            }
        ],
        "skills": ["Python", "FastAPI", "PostgreSQL"],
        "projects": [
            {
                "name": "QueryPulse",
                "description": "Async SQL profiler",
                "url": "https://github.com/riya/querypulse",
                "technologies": ["Python", "PostgreSQL"],
            }
        ],
        "interests": ["Developer Tools", "Fintech"],
        "career_goals": "Join an early-stage Indian SaaS startup as a founding engineer.",
        "target_industries": ["Fintech", "Developer Tools"],
        "target_locations": ["Bengaluru"],
        "target_roles": ["Founding Engineer", "Backend Engineer"],
        "linkedin_url": "https://www.linkedin.com/in/riyakulkarni/",
        "portfolio_url": "https://github.com/riyakulkarni",
    }

    created_resp = await client.post("/api/profile", json=payload)
    assert created_resp.status_code == 201
    created = created_resp.json()
    assert created["full_name"] == "Riya Kulkarni"
    assert created["email"] == "riya.kulkarni@example.com"
    assert created["education"][0]["institution"] == "IIT Madras"
    assert created["experience"][0]["company"] == "FinStack"
    assert created["projects"][0]["name"] == "QueryPulse"
    assert created["career_goals"].startswith("Join an early-stage")

    # Creating a second profile returns 409 Conflict
    dup_resp = await client.post("/api/profile", json=payload)
    assert dup_resp.status_code == 409

    # GET returns saved profile
    fetched = await client.get("/api/profile")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == created["id"]

    # PATCH updates profile fields cleanly
    patch_resp = await client.patch(
        "/api/profile",
        json={
            "headline": "Senior Backend Engineer",
            "skills": ["Python", "FastAPI", "PostgreSQL", "React"],
            "interests": ["Fintech", "AI Infrastructure"],
        },
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["headline"] == "Senior Backend Engineer"
    assert "React" in patch_resp.json()["skills"]


@pytest.mark.asyncio
async def test_resume_upload_validation_and_security(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Validate PDF type, size limit, malformed/encrypted PDFs, and path-traversal protection."""
    # Invalid extension
    bad_ext = await client.post(
        "/api/profile/resume",
        files={"file": ("resume.txt", b"plain text", "text/plain")},
    )
    assert bad_ext.status_code == 400

    # Spoofed extension with non-PDF bytes
    spoofed = await client.post(
        "/api/profile/resume",
        files={"file": ("fake.pdf", b"not a pdf binary", "application/pdf")},
    )
    assert spoofed.status_code == 400

    # Malformed PDF header with corrupt body
    malformed = await client.post(
        "/api/profile/resume",
        files={"file": ("broken.pdf", b"%PDF-1.4\n%%%corrupt-stream", "application/pdf")},
    )
    assert malformed.status_code == 400

    # Password-protected PDF rejected
    encrypted_bytes = _build_pdf_bytes(["Secret Resume"], password="secret")
    encrypted_resp = await client.post(
        "/api/profile/resume",
        files={"file": ("locked.pdf", encrypted_bytes, "application/pdf")},
    )
    assert encrypted_resp.status_code == 400
    assert "Password-protected" in encrypted_resp.json()["error"]["message"]

    # Oversized PDF rejected with 413
    monkeypatch.setenv("MAX_RESUME_SIZE_BYTES", "1024")
    get_settings.cache_clear()
    large_pdf = _build_pdf_bytes(
        ["Rohan Sharma", "rohan@example.com"]
        + [f"Experience entry {i}: built APIs and distributed services." for i in range(60)]
    )
    assert len(large_pdf) > 1024
    oversized_resp = await client.post(
        "/api/profile/resume",
        files={"file": ("big.pdf", large_pdf, "application/pdf")},
    )
    assert oversized_resp.status_code == 413
    monkeypatch.delenv("MAX_RESUME_SIZE_BYTES", raising=False)
    get_settings.cache_clear()

    valid_pdf = _build_pdf_bytes(["Rohan Sharma", "rohan@example.com"])

    # Path traversal filename is sanitized on upload and rejected on extract
    traversal_upload = await client.post(
        "/api/profile/resume",
        files={"file": ("../../evil/my_resume.pdf", valid_pdf, "application/pdf")},
    )
    assert traversal_upload.status_code == 201
    up_data = traversal_upload.json()
    assert up_data["original_filename"] == "my_resume.pdf"
    assert "/" not in up_data["stored_filename"]
    assert "\\" not in up_data["stored_filename"]
    assert "storage" not in str(up_data)

    traversal_extract = await client.post(
        "/api/profile/resume/extract",
        json={"stored_filename": "../../etc/passwd.pdf"},
    )
    assert traversal_extract.status_code == 400


@pytest.mark.asyncio
async def test_resume_extraction_and_non_overwrite_guarantee(
    client: AsyncClient,
) -> None:
    """Extract structured resume fields via PyMuPDF without overwriting existing profile data."""
    # Pre-create an existing saved profile
    saved_profile = await client.post(
        "/api/profile",
        json={
            "full_name": "Saved Name",
            "email": "saved@example.com",
            "headline": "Saved Headline",
            "skills": ["Go"],
        },
    )
    assert saved_profile.status_code == 201

    pdf_bytes = _build_pdf_bytes(
        [
            "Ananya Deshmukh",
            "ananya.deshmukh@example.org | +91 98765 43210",
            "https://www.linkedin.com/in/ananyadeshmukh | https://github.com/ananyad",
            "EDUCATION",
            "Indian Institute of Technology Delhi | B.Tech in Computer Science | 2022",
            "WORK EXPERIENCE",
            "Software Engineer at Razorpay | Jun 2022 - Present",
            "- Built high-throughput settlement APIs in Python and FastAPI.",
            "Backend Intern at Postman | May 2021 - Aug 2021",
            "- Improved PostgreSQL query performance.",
            "TECHNICAL SKILLS",
            "Python, FastAPI, PostgreSQL, React, Docker, AWS",
            "PROJECTS",
            "MailPulse https://github.com/ananyad/mailpulse",
            "- Lightweight outreach analytics tool built with React and FastAPI.",
            "CERTIFICATIONS",
            "- AWS Certified Developer Associate",
        ]
    )

    upload_resp = await client.post(
        "/api/profile/resume",
        files={"file": ("ananya_cv.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload_resp.status_code == 201
    stored_name = upload_resp.json()["stored_filename"]

    extract_resp = await client.post(
        "/api/profile/resume/extract",
        json={"stored_filename": stored_name},
    )
    assert extract_resp.status_code == 200
    extracted = extract_resp.json()

    assert extracted["full_name"] == "Ananya Deshmukh"
    assert extracted["email"] == "ananya.deshmukh@example.org"
    assert extracted["phone"] == "+91 98765 43210"
    assert extracted["linkedin_url"] == "https://www.linkedin.com/in/ananyadeshmukh"
    assert extracted["portfolio_url"] == "https://github.com/ananyad"
    assert extracted["university"] == "Indian Institute of Technology Delhi"
    assert extracted["degree"] == "B.Tech in Computer Science"
    assert extracted["graduation_year"] == "2022"
    assert "Razorpay" in extracted["previous_companies"]
    assert "Postman" in extracted["previous_companies"]
    assert "Python" in extracted["skills"]
    assert "FastAPI" in extracted["skills"]
    assert len(extracted["projects"]) >= 1
    assert any("AWS Certified" in cert for cert in extracted["certifications"])

    # Verify saved profile text fields were NOT overwritten by upload/extract!
    after_profile = (await client.get("/api/profile")).json()
    assert after_profile["full_name"] == "Saved Name"
    assert after_profile["email"] == "saved@example.com"
    assert after_profile["headline"] == "Saved Headline"
    assert after_profile["skills"] == ["Go"]
    # Only resume metadata was recorded
    assert after_profile["resume"]["original_filename"] == "ananya_cv.pdf"
    assert after_profile["resume"]["stored_filename"] == stored_name


@pytest.mark.asyncio
async def test_resume_extraction_sparse_pdf_missing_fields(
    client: AsyncClient,
) -> None:
    """Sparse PDFs return null/empty arrays for missing fields without inventing data."""
    sparse_pdf = _build_pdf_bytes(["Minimal Candidate Note", "Available for roles."])
    up = await client.post(
        "/api/profile/resume",
        files={"file": ("sparse.pdf", sparse_pdf, "application/pdf")},
    )
    assert up.status_code == 201

    extract = await client.post(
        "/api/profile/resume/extract",
        json={"stored_filename": up.json()["stored_filename"]},
    )
    assert extract.status_code == 200
    data = extract.json()
    assert data["email"] is None
    assert data["phone"] is None
    assert data["education"] == []
    assert data["experience"] == []
    assert data["previous_companies"] == []
    assert data["projects"] == []
    assert data["certifications"] == []
