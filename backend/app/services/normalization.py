"""Normalization, deduplication, and data-quality helpers."""

import re
from typing import Any
from urllib.parse import urlparse

from email_validator import EmailNotValidError, validate_email
from pydantic import AnyHttpUrl, TypeAdapter

_HTTP_URL_ADAPTER = TypeAdapter(AnyHttpUrl)
_WHITESPACE_RE = re.compile(r"\s+")

STARTUP_TRACKED_FIELDS = (
    "website",
    "company_linkedin_url",
    "industry",
    "description",
    "location",
    "batch",
    "source_urls",
)

FOUNDER_TRACKED_FIELDS = (
    "designation",
    "linkedin_url",
    "bio",
    "education",
    "experience",
    "skills",
    "source_urls",
)


def clean_optional_str(value: str | None) -> str | None:
    """Trim whitespace, collapse internal spaces, and map empty strings to None."""
    if value is None:
        return None
    cleaned = _WHITESPACE_RE.sub(" ", value).strip()
    return cleaned if cleaned else None


def normalize_name(value: str) -> str:
    """Normalize a startup or founder name for case-insensitive uniqueness."""
    cleaned = _WHITESPACE_RE.sub(" ", value).strip().lower()
    if not cleaned:
        raise ValueError("Name cannot be empty.")
    return cleaned


def validate_http_url(value: str | None) -> str | None:
    """Validate an HTTP/HTTPS URL and return its canonical string representation."""
    cleaned = clean_optional_str(value)
    if cleaned is None:
        return None
    parsed = _HTTP_URL_ADAPTER.validate_python(cleaned)
    return str(parsed)


def extract_domain(website: str | None) -> str | None:
    """Extract lowercase hostname without leading 'www.' from a website URL."""
    cleaned = clean_optional_str(website)
    if cleaned is None:
        return None
    parsed = urlparse(cleaned)
    host = (parsed.hostname or "").strip().lower()
    if not host:
        return None
    if host.startswith("www."):
        host = host[4:]
    return host or None


def normalize_linkedin_url(url: str | None) -> str | None:
    """Normalize a LinkedIn URL (strip scheme, www., query params, and trailing slash)."""
    validated = validate_http_url(url)
    if validated is None:
        return None
    parsed = urlparse(validated)
    host = (parsed.hostname or "").strip().lower()
    if host.startswith("www."):
        host = host[4:]
    if "linkedin.com" not in host:
        raise ValueError("LinkedIn URL must point to a linkedin.com domain.")
    path = parsed.path.rstrip("/").lower()
    if not path:
        raise ValueError("LinkedIn URL must include a valid profile or company path.")
    return f"{host}{path}"


def normalize_email_syntax(email: str) -> str:
    """Validate email syntax only (never DNS/MX) and return normalized lowercase address."""
    cleaned = email.strip()
    if not cleaned:
        raise ValueError("Email address cannot be empty.")
    try:
        info = validate_email(cleaned, check_deliverability=False)
    except EmailNotValidError as exc:
        raise ValueError(f"Invalid email address: {exc}") from exc
    return info.normalized.lower()


def merge_source_urls(
    existing: list[str] | None, additions: list[str] | None
) -> list[str]:
    """Merge and deduplicate source URL lists while preserving order."""
    merged: list[str] = []
    seen: set[str] = set()
    for url in [*(existing or []), *(additions or [])]:
        if url and url not in seen:
            seen.add(url)
            merged.append(url)
    return merged


def _is_populated(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict, set, tuple)):
        return len(value) > 0
    return True


def compute_startup_missing_fields(startup: Any) -> list[str]:
    """Return list of tracked enrichment fields currently missing on a startup."""
    return [
        field
        for field in STARTUP_TRACKED_FIELDS
        if not _is_populated(getattr(startup, field, None))
    ]


def compute_founder_missing_fields(
    founder: Any, *, email_count: int | None = None
) -> list[str]:
    """Return list of tracked enrichment fields currently missing on a founder."""
    missing = [
        field
        for field in FOUNDER_TRACKED_FIELDS
        if not _is_populated(getattr(founder, field, None))
    ]
    if email_count is not None and email_count == 0:
        missing.append("emails")
    return missing


def compute_completeness_score(total_fields: int, missing_count: int) -> float:
    """Compute 0.0-100.0 completeness percentage from tracked vs missing fields."""
    if total_fields <= 0:
        return 100.0
    populated = max(0, total_fields - missing_count)
    return round((populated / total_fields) * 100.0, 2)
