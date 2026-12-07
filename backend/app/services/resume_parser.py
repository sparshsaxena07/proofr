"""Local, open-source PDF validation and heuristic resume extraction using PyMuPDF."""

import re
from pathlib import Path
from urllib.parse import urlparse

import pymupdf

from app.core.exceptions import BadRequestError
from app.schemas.profile import (
    EducationEntry,
    ExperienceEntry,
    ProjectEntry,
    ResponsibilityEntry,
    ResumeExtractionResponse,
)
from app.services.resume_layout import (
    DocumentLine,
    ExtractedPdfDocument,
    PdfLinkAnnotation,
    document_from_plain_text,
    extract_document_from_pdf,
)

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(
    r"(?:(?:\+|00)\d{1,3}[\s.-]?)?(?:\(?\d{2,5}\)?[\s.-]?)\d{3,5}[\s.-]?\d{4,5}"
)
URL_RE = re.compile(r"https?://[^\s,;|)>\]\"']+", re.IGNORECASE)
LINKEDIN_BARE_RE = re.compile(
    r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_.-]+/?", re.IGNORECASE
)
GITHUB_BARE_RE = re.compile(
    r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9_.-]+/?", re.IGNORECASE
)
YEAR_RE = re.compile(r"\b(19\d{2}|20[0-3]\d)\b")
DATE_RANGE_RE = re.compile(
    r"(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|\b\d{4})\s*[-–—to]+\s*(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|\b\d{4}|Present|Current|Now)",
    re.IGNORECASE,
)
DATE_TOKEN_RE = re.compile(
    r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}\b",
    re.IGNORECASE,
)

SECTION_ALIASES: dict[str, str] = {
    "education": "education",
    "academic background": "education",
    "academics": "education",
    "qualifications": "education",
    "experience": "experience",
    "work experience": "experience",
    "professional experience": "experience",
    "employment": "experience",
    "employment history": "experience",
    "internships": "experience",
    "positions of responsibility": "responsibilities",
    "leadership": "responsibilities",
    "leadership & activities": "responsibilities",
    "skills": "skills",
    "technical skills": "skills",
    "core competencies": "skills",
    "technologies": "skills",
    "tech stack": "skills",
    "projects": "projects",
    "key projects": "projects",
    "personal projects": "projects",
    "academic projects": "projects",
    "certifications": "certifications",
    "certificates": "certifications",
    "licenses & certifications": "certifications",
    "achievements": "other",
    "awards": "other",
    "summary": "other",
    "objective": "other",
    "interests": "other",
    "publications": "other",
}

DEGREE_KEYWORDS = (
    "b.tech",
    "btech",
    "b.e",
    "b.sc",
    "b.com",
    "b.a",
    "bachelor",
    "m.tech",
    "mtech",
    "m.e",
    "m.sc",
    "mba",
    "mca",
    "master",
    "ph.d",
    "phd",
    "diploma",
    "post graduate",
    "pgdm",
)

INSTITUTION_KEYWORDS = (
    "university",
    "institute",
    "college",
    "school",
    "iit",
    "nit",
    "iiit",
    "bits",
    "academy",
    "polytechnic",
)

KNOWN_TECH_SKILLS = [
    "Python",
    "JavaScript",
    "TypeScript",
    "Java",
    "C++",
    "C#",
    "Go",
    "Rust",
    "SQL",
    "FastAPI",
    "Django",
    "Flask",
    "React",
    "Next.js",
    "Node.js",
    "Express",
    "Vue.js",
    "Angular",
    "Tailwind CSS",
    "HTML",
    "CSS",
    "PostgreSQL",
    "MySQL",
    "MongoDB",
    "Redis",
    "SQLAlchemy",
    "Alembic",
    "Docker",
    "Kubernetes",
    "AWS",
    "GCP",
    "Azure",
    "Git",
    "Linux",
    "GraphQL",
    "REST API",
    "PyTorch",
    "TensorFlow",
    "Scikit-learn",
    "Pandas",
    "NumPy",
    "LangChain",
    "Kafka",
    "RabbitMQ",
    "Celery",
    "CI/CD",
]


def validate_pdf_bytes(content: bytes) -> int:
    """Validate that uploaded bytes are a readable, unencrypted, non-empty PDF."""
    if not content:
        raise BadRequestError("Uploaded PDF file is empty.")

    if not content.lstrip().startswith(b"%PDF-"):
        raise BadRequestError("Uploaded file is not a valid PDF document.")

    try:
        doc = pymupdf.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise BadRequestError("Uploaded PDF is malformed or unreadable.") from exc

    try:
        if doc.needs_pass or doc.is_encrypted:
            raise BadRequestError(
                "Password-protected PDFs are not supported. Please upload an unlocked PDF."
            )
        page_count = doc.page_count
        if page_count <= 0:
            raise BadRequestError("Uploaded PDF contains no pages.")
        return page_count
    finally:
        doc.close()


def extract_text_from_pdf(pdf_path: Path) -> str:
    """Extract reconstructed, layout-aware plain text from a stored PDF."""
    return extract_document_from_pdf(pdf_path).text


def _strip_bullet(line: str) -> str:
    return re.sub(r"^[\s•●▪◦\-*]+", "", line).strip()


def _split_sections(lines: list[str]) -> tuple[list[str], dict[str, list[str]]]:
    header_lines: list[str] = []
    sections: dict[str, list[str]] = {
        "education": [],
        "experience": [],
        "skills": [],
        "projects": [],
        "certifications": [],
        "other": [],
    }
    current_section: str | None = None

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        normalized_heading = re.sub(r"[:\-–—]+$", "", line).strip().lower()
        if normalized_heading in SECTION_ALIASES:
            current_section = SECTION_ALIASES[normalized_heading]
            continue

        if current_section is None:
            header_lines.append(line)
        else:
            sections[current_section].append(line)

    return header_lines, sections


def _extract_full_name(header_lines: list[str]) -> str | None:
    for line in header_lines[:6]:
        candidate = _strip_bullet(line)
        if not candidate:
            continue
        if (
            "@" in candidate
            or "http" in candidate.lower()
            or "linkedin.com" in candidate.lower()
            or "github.com" in candidate.lower()
            or any(ch.isdigit() for ch in candidate)
        ):
            continue
        lowered = candidate.lower()
        if lowered in {"resume", "curriculum vitae", "cv"}:
            continue
        words = candidate.split()
        if 2 <= len(words) <= 5 and all(
            re.match(r"^[A-Za-z.'-]+$", word) for word in words
        ):
            return candidate
    return None


def _extract_phone(text: str) -> str | None:
    for match in PHONE_RE.finditer(text[:1200]):
        raw = match.group(0).strip()
        digits = re.sub(r"\D", "", raw)
        if 10 <= len(digits) <= 15:
            return raw
    return None


def _extract_education(lines: list[str]) -> list[EducationEntry]:
    entries: list[EducationEntry] = []
    current: dict[str, str] | None = None

    for raw in lines:
        line = _strip_bullet(raw)
        if not line:
            continue

        years = YEAR_RE.findall(line)
        grad_year = years[-1] if years else ""
        lower = line.lower()
        has_degree = any(kw in lower for kw in DEGREE_KEYWORDS)
        has_inst = any(kw in lower for kw in INSTITUTION_KEYWORDS)

        if has_inst or (has_degree and current is None):
            if current and (current["institution"] or current["degree"]):
                entries.append(EducationEntry(**current))

            parts = [p.strip() for p in re.split(r"\s*[|•—–-]\s*", line) if p.strip()]
            institution = ""
            degree = ""
            for part in parts:
                p_low = part.lower()
                if any(kw in p_low for kw in INSTITUTION_KEYWORDS) and not institution:
                    institution = part
                elif any(kw in p_low for kw in DEGREE_KEYWORDS) and not degree:
                    degree = part
            if not institution and has_inst:
                institution = parts[0] if parts else line
            if not degree and has_degree:
                degree = line if not institution else ""

            current = {
                "institution": institution,
                "degree": degree,
                "graduation_year": grad_year,
            }
        elif current is not None:
            if has_degree and not current["degree"]:
                current["degree"] = line
            if grad_year and not current["graduation_year"]:
                current["graduation_year"] = grad_year

    if current and (current["institution"] or current["degree"]):
        entries.append(EducationEntry(**current))

    return entries


def _extract_experience(lines: list[str]) -> list[ExperienceEntry]:
    entries: list[ExperienceEntry] = []
    current: dict[str, str] | None = None

    for raw in lines:
        trimmed = raw.strip()
        is_bullet = trimmed.startswith(("-", "*", "•", "●", "▪"))
        line = _strip_bullet(trimmed)
        if not line:
            continue

        date_match = DATE_RANGE_RE.search(line)
        if not is_bullet and (date_match or "|" in line or " at " in line.lower()):
            if current and (current["company"] or current["role"]):
                entries.append(ExperienceEntry(**current))

            duration = date_match.group(0).strip() if date_match else ""
            header_part = (
                line.replace(duration, "").strip(" |,-–—") if duration else line
            )

            role = ""
            company = ""
            if " at " in header_part.lower():
                idx = header_part.lower().index(" at ")
                role = header_part[:idx].strip(" ,-|")
                company = header_part[idx + 4 :].strip(" ,-|")
            elif "|" in header_part:
                pieces = [p.strip() for p in header_part.split("|") if p.strip()]
                role = pieces[0] if pieces else ""
                company = pieces[1] if len(pieces) > 1 else ""
            elif " - " in header_part or " — " in header_part or " – " in header_part:
                pieces = [
                    p.strip()
                    for p in re.split(r"\s+[-–—]\s+", header_part)
                    if p.strip()
                ]
                role = pieces[0] if pieces else ""
                company = pieces[1] if len(pieces) > 1 else ""
            else:
                company = header_part

            current = {
                "company": company,
                "role": role,
                "duration": duration,
                "description": "",
            }
        elif current is not None:
            if not current["role"] and not is_bullet:
                current["role"] = line
            else:
                current["description"] = (
                    f"{current['description']} {line}".strip()
                    if current["description"]
                    else line
                )

    if current and (current["company"] or current["role"]):
        entries.append(ExperienceEntry(**current))

    return entries


def _extract_skills(skill_lines: list[str], full_text: str) -> list[str]:
    skills: list[str] = []
    seen_lower: set[str] = set()

    def _add(item: str) -> None:
        cleaned = re.sub(r"\s+", " ", item).strip(" .:-")
        if not cleaned or len(cleaned) > 45:
            return
        key = cleaned.lower()
        if key not in seen_lower:
            seen_lower.add(key)
            skills.append(cleaned)

    for raw in skill_lines:
        line = _strip_bullet(raw)
        if ":" in line:
            _, _, line = line.partition(":")
        for token in re.split(r"[,|•/]+", line):
            _add(token)

    for known in KNOWN_TECH_SKILLS:
        pattern = re.compile(rf"(?<!\w){re.escape(known)}(?!\w)", re.IGNORECASE)
        if pattern.search(full_text):
            _add(known)

    return skills


def _extract_projects(lines: list[str]) -> list[ProjectEntry]:
    entries: list[ProjectEntry] = []
    current: dict[str, object] | None = None

    for raw in lines:
        trimmed = raw.strip()
        is_bullet = trimmed.startswith(("-", "*", "•", "●", "▪"))
        line = _strip_bullet(trimmed)
        if not line:
            continue

        url_match = URL_RE.search(line)
        url = url_match.group(0).rstrip(".,)") if url_match else ""

        if not is_bullet and len(line.split()) <= 12:
            if current and current["name"]:
                entries.append(ProjectEntry(**current))
            name_clean = line.replace(url, "").strip(" |:-–—") if url else line
            techs = [
                skill
                for skill in KNOWN_TECH_SKILLS
                if re.search(rf"(?<!\w){re.escape(skill)}(?!\w)", line, re.IGNORECASE)
            ]
            current = {
                "name": name_clean,
                "description": "",
                "url": url,
                "technologies": techs,
            }
        elif current is not None:
            if url and not current["url"]:
                current["url"] = url
            desc = str(current["description"])
            current["description"] = f"{desc} {line}".strip() if desc else line
            existing_techs = list(current["technologies"])
            for skill in KNOWN_TECH_SKILLS:
                if (
                    skill not in existing_techs
                    and re.search(
                        rf"(?<!\w){re.escape(skill)}(?!\w)", line, re.IGNORECASE
                    )
                ):
                    existing_techs.append(skill)
            current["technologies"] = existing_techs

    if current and current["name"]:
        entries.append(ProjectEntry(**current))

    return entries


def _extract_certifications(lines: list[str]) -> list[str]:
    certs: list[str] = []
    for raw in lines:
        cleaned = _strip_bullet(raw)
        if cleaned and cleaned not in certs:
            certs.append(cleaned)
    return certs


def _date_parts(value: str) -> tuple[str | None, str | None]:
    match = DATE_RANGE_RE.search(value)
    if not match:
        return None, None
    raw = re.sub(r"\s+", " ", match.group(0)).strip()
    parts = re.split(r"\s+(?:[-–—]|to)\s+", raw, maxsplit=1, flags=re.IGNORECASE)
    if len(parts) != 2:
        return raw, None
    end = None if parts[1].lower() in {"present", "current", "now"} else parts[1]
    return parts[0], end


def _clean_artifacts(value: str) -> str:
    """Remove replacement glyphs and common PDF icon artifacts without changing content."""
    value = value.replace(chr(0xFFFD), " ").replace(chr(0x00A7), " ")
    return re.sub(r"\s+", " ", value).strip(" |:-–—")


def _annotation_label(document: ExtractedPdfDocument, annotation: PdfLinkAnnotation) -> str:
    """Return the visible text line intersecting an annotation rectangle."""
    if annotation.label:
        return annotation.label
    best: tuple[float, DocumentLine] | None = None
    for line in document.lines:
        if line.page != annotation.page:
            continue
        overlap_x = max(0.0, min(line.x1, annotation.x1) - max(line.x0, annotation.x0))
        overlap_y = max(0.0, min(line.y1, annotation.y1) - max(line.y0, annotation.y0))
        overlap = overlap_x * overlap_y
        if overlap > 0 and (best is None or overlap > best[0]):
            best = (overlap, line)
    return best[1].text if best else ""


def _classify_profile_links(
    document: ExtractedPdfDocument,
) -> tuple[dict[str, str | None], list[str]]:
    """Classify header annotations by visible label first and hostname second."""
    first_section_y = min(
        (line.y0 for line in document.lines if line.text.strip().lower() in SECTION_ALIASES),
        default=float("inf"),
    )
    result: dict[str, str | None] = {
        "linkedin_url": None,
        "github_url": None,
        "leetcode_url": None,
        "codeforces_url": None,
        "portfolio_url": None,
    }
    other_links: list[str] = []
    for annotation in document.link_annotations:
        if annotation.link_type != "uri":
            continue
        line = next(
            (candidate for candidate in document.lines
             if candidate.page == annotation.page
             and candidate.y0 < first_section_y
             and max(0.0, min(candidate.x1, annotation.x1) - max(candidate.x0, annotation.x0)) > 0
             and max(0.0, min(candidate.y1, annotation.y1) - max(candidate.y0, annotation.y0)) > 0),
            None,
        )
        if line is None:
            continue
        label = _annotation_label(document, annotation).lower()
        host = (urlparse(annotation.uri).hostname or "").lower()
        if "linkedin" in label or "linkedin.com" in host:
            key = "linkedin_url"
        elif "github" in label or host == "github.com" or host.endswith(".github.com"):
            key = "github_url"
        elif "leetcode" in label or "leetcode.com" in host:
            key = "leetcode_url"
        elif "codeforces" in label or "codeforces.com" in host:
            key = "codeforces_url"
        elif label in {"portfolio", "personal website", "website"}:
            key = "portfolio_url"
        else:
            if annotation.uri not in other_links:
                other_links.append(annotation.uri)
            continue
        if result[key] is None:
            result[key] = annotation.uri
    return result, other_links


def _split_layout_sections(document: ExtractedPdfDocument) -> tuple[list[str], dict[str, list[DocumentLine]]]:
    sections: dict[str, list[DocumentLine]] = {
        "education": [], "experience": [], "skills": [], "projects": [],
        "certifications": [], "responsibilities": [], "other": [],
    }
    header: list[str] = []
    current: str | None = None
    for line in document.lines:
        heading = re.sub(r"[:\-–—]+$", "", line.text).strip().lower()
        if heading in SECTION_ALIASES:
            current = SECTION_ALIASES[heading]
            continue
        if current is None:
            header.append(line.text)
        else:
            sections[current].append(line)
    return header, sections


def _parse_layout_experience(lines: list[DocumentLine]) -> list[ExperienceEntry]:
    entries: list[ExperienceEntry] = []
    current: dict[str, object] | None = None
    header_x = min((line.x0 for line in lines if not line.is_bullet), default=0.0) + 8.0
    for line in lines:
        text = _clean_artifacts(line.text)
        date_match = DATE_RANGE_RE.search(text)
        if not line.is_bullet and date_match and line.x0 <= header_x:
            if current and (current["company"] or current["designation"]):
                entries.append(ExperienceEntry(**current))
            company = _clean_artifacts(text[:date_match.start()])
            designation = None
            if " at " in company.lower():
                role_end = company.lower().index(" at ")
                designation = company[:role_end].strip()
                company = company[role_end + 4 :].strip()
            current = {"company": company or None, "designation": designation,
                       "start_date": _date_parts(text)[0], "end_date": _date_parts(text)[1],
                       "duration": date_match.group(0), "description": "", "location": None}
            continue
        if current is None:
            continue
        if not line.is_bullet and not current["designation"] and line.x0 <= header_x:
            parts = [p.strip() for p in text.split("|") if p.strip()]
            current["designation"] = parts[0] if parts else text
            if len(parts) > 1:
                current["location"] = parts[1]
            elif text.lower() in {"remote", "hybrid", "on-site", "onsite"}:
                current["location"] = text
            continue
        if line.is_bullet or line.x0 >= 48:
            current["description"] = f"{current['description']} {text}".strip()
    if current and (current["company"] or current["designation"]):
        entries.append(ExperienceEntry(**current))
    return entries


def _parse_layout_responsibilities(lines: list[DocumentLine]) -> list[ResponsibilityEntry]:
    entries: list[ResponsibilityEntry] = []
    current: dict[str, object] | None = None
    header_x = min((line.x0 for line in lines if not line.is_bullet), default=0.0) + 8.0
    for line in lines:
        text = _clean_artifacts(line.text)
        date_match = DATE_RANGE_RE.search(text)
        if not line.is_bullet and date_match and line.x0 <= header_x:
            if current and (current["role"] or current["organization"]):
                entries.append(ResponsibilityEntry(**current))
            before = _clean_artifacts(text[:date_match.start()])
            parts = [p.strip() for p in before.split("|") if p.strip()]
            current = {"role": parts[0] if parts else before,
                       "organization": parts[1] if len(parts) > 1 else None,
                       "start_date": _date_parts(text)[0], "end_date": _date_parts(text)[1],
                       "duration": date_match.group(0), "description": ""}
        elif current and (line.is_bullet or line.x0 >= 48):
            current["description"] = f"{current['description']} {text}".strip()
    if current and (current["role"] or current["organization"]):
        entries.append(ResponsibilityEntry(**current))
    return entries


def _parse_layout_projects(lines: list[DocumentLine]) -> list[ProjectEntry]:
    entries: list[ProjectEntry] = []
    current: dict[str, object] | None = None
    header_x = min((line.x0 for line in lines if not line.is_bullet), default=0.0) + 8.0
    for line in lines:
        text = _clean_artifacts(line.text)
        date_match = DATE_RANGE_RE.search(text)
        single_date = DATE_TOKEN_RE.search(text)
        if not line.is_bullet and line.x0 <= header_x and not date_match and not single_date:
            if current and current["title"]:
                entries.append(ProjectEntry(**current))
            title = re.sub(r"\s+\d+\s*$", "", _clean_artifacts(text)).strip()
            current = {"title": title or None, "project_url": next(iter(line.links), None),
                       "technologies": [], "description": "", "start_date": None, "end_date": None}
            continue
        if current is None:
            continue
        if not line.is_bullet and line.x0 <= header_x and (date_match or single_date):
            date_token = date_match or single_date
            tech_text = _clean_artifacts(text[:date_token.start()]).strip(" ,")
            current["technologies"] = [p.strip() for p in tech_text.split(",") if p.strip()]
            current["start_date"] = _date_parts(text)[0] or date_token.group(0)
            current["end_date"] = _date_parts(text)[1]
            if line.links and not current["project_url"]:
                current["project_url"] = next(iter(line.links), None)
        elif line.is_bullet or line.x0 >= 48:
            if "logo" in text.lower() and not line.is_bullet:
                continue
            current["description"] = f"{current['description']} {text}".strip()
    if current and current["title"]:
        entries.append(ProjectEntry(**current))
    return entries


def parse_resume_document(document: ExtractedPdfDocument, *, stored_filename: str) -> ResumeExtractionResponse:
    """Parse a layout-aware PDF document while retaining section and line associations."""
    header_lines, sections = _split_layout_sections(document)
    text = document.text
    lines = [line.text for line in document.lines]

    full_name = _extract_full_name(header_lines)
    email_match = EMAIL_RE.search(text)
    email = email_match.group(0).lower() if email_match else None
    phone = _extract_phone(text)

    linkedin_match = LINKEDIN_BARE_RE.search(text)
    linkedin_url = None
    if linkedin_match:
        raw_li = linkedin_match.group(0).rstrip(".,)")
        linkedin_url = (
            raw_li if raw_li.lower().startswith("http") else f"https://{raw_li}"
        )

    portfolio_url = None
    github_match = GITHUB_BARE_RE.search(text)
    if github_match:
        raw_gh = github_match.group(0).rstrip(".,)")
        portfolio_url = (
            raw_gh if raw_gh.lower().startswith("http") else f"https://{raw_gh}"
        )
    else:
        for url in URL_RE.findall("\n".join(header_lines)):
            cleaned_url = url.rstrip(".,)")
            if "linkedin.com" not in cleaned_url.lower():
                portfolio_url = cleaned_url
                break

    classified_links, other_links = _classify_profile_links(document)
    linkedin_url = classified_links["linkedin_url"] or linkedin_url
    portfolio_url = classified_links["portfolio_url"] or portfolio_url

    education = _extract_education([line.text for line in sections["education"]])
    university = education[0].institution or None if education else None
    degree = education[0].degree or None if education else None
    graduation_year = education[0].graduation_year or None if education else None

    experience = _parse_layout_experience(sections["experience"])
    previous_companies: list[str] = []
    for item in experience:
        if item.company and item.company not in previous_companies:
            previous_companies.append(item.company)

    skills = _extract_skills([line.text for line in sections["skills"]], text)
    projects = _parse_layout_projects(sections["projects"])
    certifications = _extract_certifications([line.text for line in sections["certifications"]])
    responsibilities = _parse_layout_responsibilities(sections["responsibilities"])

    notes = [
        "Extracted locally using PyMuPDF and rule-based heuristics.",
        "Review and edit extracted values before clicking Save Profile.",
    ]

    return ResumeExtractionResponse(
        stored_filename=stored_filename,
        full_name=full_name,
        email=email,
        phone=phone,
        linkedin_url=linkedin_url,
        github_url=classified_links["github_url"],
        leetcode_url=classified_links["leetcode_url"],
        codeforces_url=classified_links["codeforces_url"],
        other_links=other_links,
        portfolio_url=portfolio_url,
        education=education,
        university=university,
        degree=degree,
        graduation_year=graduation_year,
        experience=experience,
        positions_of_responsibility=responsibilities,
        previous_companies=previous_companies,
        skills=skills,
        projects=projects,
        certifications=certifications,
        extraction_notes=notes,
    )


def parse_resume_text(text: str, *, stored_filename: str) -> ResumeExtractionResponse:
    """Parse plain text through the same generic parser using synthetic layout lines."""
    return parse_resume_document(document_from_plain_text(text), stored_filename=stored_filename)
