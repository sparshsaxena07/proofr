"""Regression coverage for the supplied one-page resume PDF."""

from pathlib import Path

from app.services.resume_layout import (
    PdfLinkAnnotation,
    document_from_plain_text,
    extract_document_from_pdf,
)
from app.services.resume_parser import parse_resume_document


FIXTURE = Path(__file__).parents[1] / "storage" / "resumes" / "4842d29b75e94f9f99e660212aa71afd.pdf"


def test_layout_aware_parser_preserves_resume_entry_associations() -> None:
    document = extract_document_from_pdf(FIXTURE)
    result = parse_resume_document(document, stored_filename=FIXTURE.name)

    assert result.linkedin_url == "https://www.linkedin.com/in/sparsh-saxena007"
    assert result.github_url == "https://github.com/sparshsaxena07"
    assert result.leetcode_url == "https://leetcode.com/u/sparsh_007/"
    assert result.codeforces_url == "https://codeforces.com/profile/sparsh007"
    assert any(
        annotation.link_type == "mailto"
        and annotation.uri == "mailto:sparshsaxena056@gmail.com"
        for annotation in document.link_annotations
    )

    assert [(item.company, item.designation, item.location, item.start_date, item.end_date)
            for item in result.experience] == [
        ("TrippinPal Travels Private Limited", "Full Stack Developer Intern", "Remote", "Mar 2026", "May 2026"),
        ("21CC Education", "Full Stack Developer Intern", "Remote", "Dec 2025", "Jan 2026"),
    ]
    assert "Resolved flight OTA integration failures" in (result.experience[0].description or "")
    assert "Engineered a Groovy/Grails JobSkillExtractionService" in (result.experience[1].description or "")

    assert len(result.projects) == 2
    assert result.projects[0].title == "Research Paper Analysis Platform"
    assert result.projects[0].start_date == "Jan 2026"
    assert result.projects[0].technologies == [
        "Next.js", "FastAPI", "PostgreSQL", "pgvector", "OpenAI", "Docker"
    ]
    assert result.projects[0].project_url == "https://research-paper-assistant-sand.vercel.app/login"
    assert "Architected an intent-routed RAG engine" in (result.projects[0].description or "")

    assert result.projects[1].title == "CampusFlow: AI-Powered Academic Suite"
    assert result.projects[1].start_date == "Jul 2025"
    assert result.projects[1].technologies == ["React", "Node.js", "MongoDB", "face-api.js"]
    assert result.projects[1].project_url == "https://campus-flow-prod.vercel.app"
    assert "constraint-checked randomized greedy timetable" in (result.projects[1].description or "")

    assert [(item.role, item.organization) for item in result.positions_of_responsibility] == [
        ("Senior Coordinator", "Training and Placement Cell, IIIT Surat"),
        ("Core Member & Junior Creator", "GDG IIIT Surat"),
    ]

    assert result.projects[0].project_url == "https://research-paper-assistant-sand.vercel.app/login"
    assert result.projects[1].project_url == "https://campus-flow-prod.vercel.app"
    assert result.github_url != result.projects[0].project_url
    assert result.github_url != result.projects[1].project_url


def test_plain_text_resume_without_annotations_still_parses() -> None:
    result = parse_resume_document(
        document_from_plain_text(
            "Taylor Example\n"
            "Experience\n"
            "Engineer at Example Co | Jan 2024 - Present\n"
            "- Built APIs\n"
            "Projects\n"
            "Demo App\n"
            "React | Jan 2023\n"
            "- Built a demo\n"
        ),
        stored_filename="plain-text.pdf",
    )

    assert result.linkedin_url is None
    assert result.github_url is None
    assert result.other_links == []
    assert result.projects[0].project_url is None


def test_unknown_header_annotation_is_preserved() -> None:
    document = document_from_plain_text("Taylor Example\nCustom Profile\nExperience")
    document.link_annotations = [
        PdfLinkAnnotation(
            link_type="uri",
            uri="https://example.com/custom-profile",
            page=1,
            x0=50,
            y0=50,
            x1=120,
            y1=62,
            label="Custom Profile",
        )
    ]
    result = parse_resume_document(document, stored_filename="unknown-links.pdf")

    assert result.other_links == ["https://example.com/custom-profile"]
