"""Centralized, configurable weights and domain vocabulary for the matching engine."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MatchingWeights:
    """Factor weights summing to 1.0 (100%) for rule-based matching."""

    industry_interest: float = 0.30
    technical_skills: float = 0.25
    education_experience: float = 0.20
    project_domain: float = 0.15
    career_goals: float = 0.10

    # Hybrid blend when semantic embeddings are available
    rule_blend: float = 0.70
    semantic_blend: float = 0.30
    model_version: str = "hybrid-v1"


DEFAULT_MATCHING_WEIGHTS = MatchingWeights()

STOPWORDS: frozenset[str] = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "built",
        "building",
        "by",
        "company",
        "for",
        "from",
        "in",
        "into",
        "is",
        "it",
        "of",
        "on",
        "or",
        "our",
        "platform",
        "product",
        "startup",
        "that",
        "the",
        "their",
        "this",
        "to",
        "using",
        "we",
        "with",
        "work",
        "working",
        "years",
    }
)

INDUSTRY_SYNONYMS: dict[str, tuple[str, ...]] = {
    "fintech": ("financial", "payments", "banking", "lending", "wealth", "treasury", "upi"),
    "ai": ("artificial intelligence", "machine learning", "ml", "llm", "genai", "deep learning"),
    "ai infrastructure": ("llm", "mlops", "vector", "inference", "gpu", "ai", "model serving"),
    "developer tools": ("devtools", "api", "sdk", "cli", "testing", "observability", "ci/cd"),
    "devtools": ("developer tools", "api", "sdk", "cli", "testing", "observability"),
    "saas": ("b2b software", "enterprise software", "cloud software", "workflow"),
    "b2b saas": ("saas", "enterprise", "b2b", "workflow", "automation"),
    "healthtech": ("healthcare", "medical", "clinical", "diagnostics", "telemedicine"),
    "edtech": ("education", "learning", "upskilling", "courses"),
    "ecommerce": ("e-commerce", "retail", "commerce", "d2c", "marketplace"),
    "e-commerce": ("ecommerce", "retail", "commerce", "d2c", "marketplace"),
    "logistics": ("supply chain", "delivery", "freight", "fulfillment", "warehousing"),
    "climatetech": ("climate", "clean energy", "sustainability", "ev", "solar"),
}
