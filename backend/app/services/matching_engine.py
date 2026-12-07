"""Explainable hybrid matching engine combining rule-based signals and semantic similarity."""

import re
from dataclasses import dataclass
from typing import Any

from app.models.founder import Founder
from app.models.startup import Startup
from app.models.user_profile import UserProfile
from app.services.matching_config import (
    DEFAULT_MATCHING_WEIGHTS,
    INDUSTRY_SYNONYMS,
    STOPWORDS,
    MatchingWeights,
)


@dataclass(slots=True)
class MatchEvaluation:
    """Deterministic, explainable evaluation output for one (user, startup, founder) pair."""

    score: float
    match_reasons: list[str]
    score_breakdown: dict[str, Any]


def _tokenize(text: str | None) -> set[str]:
    if not text:
        return set()
    tokens = re.findall(r"[a-z0-9+#.-]{2,}", text.lower())
    return {t for t in tokens if t not in STOPWORDS and not t.isdigit()}


def _phrase_in_text(phrase: str, text_lower: str) -> bool:
    cleaned = phrase.strip().lower()
    if not cleaned:
        return False
    pattern = rf"(?<!\w){re.escape(cleaned)}(?!\w)"
    return bool(re.search(pattern, text_lower))


def _normalize_org_name(name: str | None) -> str:
    if not name:
        return ""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", name.lower())
    return " ".join(cleaned.split())


def _extract_founder_education_names(founder: Founder | None) -> list[str]:
    if founder is None or not founder.education:
        return []
    names: list[str] = []
    for item in founder.education:
        if isinstance(item, str) and item.strip():
            names.append(item.strip())
        elif isinstance(item, dict):
            inst = str(item.get("institution") or item.get("school") or "").strip()
            if inst:
                names.append(inst)
    return names


def _extract_founder_experience_text_and_companies(
    founder: Founder | None,
) -> tuple[list[str], str]:
    if founder is None or not founder.experience:
        return [], ""
    companies: list[str] = []
    parts: list[str] = []
    for item in founder.experience:
        if isinstance(item, str) and item.strip():
            parts.append(item.strip())
        elif isinstance(item, dict):
            comp = str(item.get("company") or "").strip()
            role = str(item.get("designation") or item.get("role") or "").strip()
            desc = str(item.get("description") or "").strip()
            if comp:
                companies.append(comp)
            parts.extend([p for p in (comp, role, desc) if p])
    return companies, " ".join(parts)


def build_user_semantic_text(user: UserProfile) -> str:
    """Build a concise text representation of the user's profile for embedding."""
    parts = [
        user.headline or "",
        user.bio or "",
        f"Skills: {', '.join(user.skills or [])}" if user.skills else "",
        f"Interests: {', '.join(user.interests or [])}" if user.interests else "",
        (
            f"Target industries: {', '.join(user.target_industries or [])}"
            if user.target_industries
            else ""
        ),
        (
            f"Target roles: {', '.join(user.target_roles or [])}"
            if user.target_roles
            else ""
        ),
        f"Career goals: {user.career_goals}" if user.career_goals else "",
    ]
    for proj in user.projects or []:
        if isinstance(proj, dict):
            parts.append(
                " ".join(
                    str(proj.get(k) or "")
                    for k in ("title", "name", "description")
                    if proj.get(k)
                )
            )
    return "\n".join(p for p in parts if p.strip())


def build_candidate_semantic_text(
    startup: Startup, founder: Founder | None
) -> str:
    """Build a concise text representation of startup + founder for embedding."""
    parts = [
        f"Startup: {startup.name}",
        f"Industry: {startup.industry}" if startup.industry else "",
        f"Location: {startup.location}" if startup.location else "",
        startup.description or "",
    ]
    if founder is not None:
        _, exp_text = _extract_founder_experience_text_and_companies(founder)
        parts.extend(
            [
                f"Founder: {founder.name}",
                f"Designation: {founder.designation}" if founder.designation else "",
                founder.bio or "",
                f"Skills: {', '.join(founder.skills or [])}" if founder.skills else "",
                exp_text,
            ]
        )
    return "\n".join(p for p in parts if p.strip())


def evaluate_match(
    *,
    user: UserProfile,
    startup: Startup,
    founder: Founder | None,
    semantic_similarity: float | None = None,
    semantic_model_name: str | None = None,
    weights: MatchingWeights = DEFAULT_MATCHING_WEIGHTS,
) -> MatchEvaluation:
    """Compute a deterministic, explainable hybrid score and factual match reasons."""
    reasons: list[str] = []

    startup_industry = (startup.industry or "").strip()
    startup_desc = (startup.description or "").strip()
    startup_location = (startup.location or "").strip()
    startup_text_lower = f"{startup_industry} {startup_desc}".lower()

    founder_skills_list = list(founder.skills or []) if founder else []
    founder_bio = (founder.bio or "").strip() if founder else ""
    founder_designation = (founder.designation or "").strip() if founder else ""
    founder_companies, founder_exp_text = _extract_founder_experience_text_and_companies(
        founder
    )
    founder_institutions = _extract_founder_education_names(founder)

    combined_target_lower = " ".join(
        [
            startup_industry,
            startup_desc,
            founder_bio,
            " ".join(founder_skills_list),
            founder_exp_text,
        ]
    ).lower()

    # Evidence coverage check (prevents empty/sparse records from getting inflated scores)
    target_evidence_flags = [
        bool(startup_industry),
        bool(startup_desc),
        bool(startup_location),
        bool(founder_bio or founder_skills_list or founder_exp_text or founder_institutions),
    ]
    evidence_coverage = sum(1 for flag in target_evidence_flags if flag) / len(
        target_evidence_flags
    )

    # 1) Industry and interest similarity (30%)
    user_industries = [i.strip() for i in (user.target_industries or []) if i.strip()]
    user_interests = [i.strip() for i in (user.interests or []) if i.strip()]
    matched_industries: list[str] = []
    matched_interests: list[str] = []

    def _matches_industry_or_text(term: str) -> bool:
        t_low = term.lower()
        if _phrase_in_text(t_low, startup_text_lower):
            return True
        for syn in INDUSTRY_SYNONYMS.get(t_low, ()):
            if _phrase_in_text(syn, startup_text_lower):
                return True
        return False

    if startup_text_lower.strip():
        for ind in user_industries:
            if _matches_industry_or_text(ind):
                matched_industries.append(ind)
        for interest in user_interests:
            if _matches_industry_or_text(interest):
                matched_interests.append(interest)

    total_pref_terms = len(user_industries) + len(user_interests)
    if total_pref_terms > 0 and startup_text_lower.strip():
        matched_pref_count = len(matched_industries) + len(matched_interests)
        industry_score = min(
            100.0, (matched_pref_count / min(total_pref_terms, 3)) * 100.0
        )
    else:
        industry_score = 0.0

    if matched_industries:
        reasons.append(
            f"Your target industry preference ({', '.join(matched_industries)}) aligns with {startup.name}"
            + (f" ({startup_industry})." if startup_industry else ".")
        )
    if matched_interests:
        reasons.append(
            f"Your interest in {', '.join(matched_interests)} overlaps with {startup.name}'s focus area."
        )

    # 2) Technical skill overlap (25%)
    user_skills = [s.strip() for s in (user.skills or []) if s.strip()]
    matched_skills: list[str] = []
    if user_skills and combined_target_lower.strip():
        for skill in user_skills:
            if _phrase_in_text(skill, combined_target_lower):
                matched_skills.append(skill)

    if user_skills and matched_skills:
        skill_score = min(
            100.0, (len(matched_skills) / min(len(user_skills), 5)) * 100.0
        )
        reasons.append(
            f"Your {', '.join(matched_skills[:5])} skill(s) align with available {startup.name}"
            + (f" and {founder.name}" if founder else "")
            + " details."
        )
    else:
        skill_score = 0.0

    # 3) Education and experience relevance (20%)
    user_edu_institutions = [
        _normalize_org_name(e.get("institution"))
        for e in (user.education or [])
        if isinstance(e, dict) and e.get("institution")
    ]
    user_exp_companies = [
        _normalize_org_name(e.get("company"))
        for e in (user.experience or [])
        if isinstance(e, dict) and e.get("company")
    ]
    founder_inst_map = {
        _normalize_org_name(inst): inst
        for inst in founder_institutions
        if _normalize_org_name(inst)
    }
    founder_comp_map = {
        _normalize_org_name(comp): comp
        for comp in founder_companies
        if _normalize_org_name(comp)
    }

    shared_institutions = [
        founder_inst_map[norm]
        for norm in user_edu_institutions
        if norm and norm in founder_inst_map
    ]
    shared_companies = [
        founder_comp_map[norm]
        for norm in user_exp_companies
        if norm and norm in founder_comp_map
    ]

    # Functional/domain keyword overlap between user's experience and startup/founder background
    user_exp_tokens = _tokenize(
        " ".join(
            f"{e.get('designation') or e.get('role') or ''} {e.get('description') or ''}"
            for e in (user.experience or [])
            if isinstance(e, dict)
        )
    )
    target_bg_tokens = _tokenize(
        f"{startup_desc} {founder_bio} {founder_exp_text} {founder_designation}"
    )
    bg_overlap = sorted(user_exp_tokens & target_bg_tokens)

    edu_exp_score = 0.0
    if shared_institutions:
        edu_exp_score += 50.0
        reasons.append(
            f"Verified shared education institution: {', '.join(shared_institutions)}."
        )
    if shared_companies:
        edu_exp_score += 50.0
        reasons.append(
            f"Verified shared previous employer: {', '.join(shared_companies)}."
        )
    if bg_overlap and (user_exp_tokens and target_bg_tokens):
        overlap_ratio = len(bg_overlap) / min(len(user_exp_tokens), 8)
        edu_exp_score += min(60.0, overlap_ratio * 60.0)
        if not shared_institutions and not shared_companies:
            reasons.append(
                f"Your prior experience keywords ({', '.join(bg_overlap[:4])}) relate to available role and domain context."
            )
    edu_exp_score = min(100.0, edu_exp_score)

    # 4) Project and domain similarity (15%)
    matched_projects: list[str] = []
    project_tech_matches: set[str] = set()
    project_keyword_hits: set[str] = set()

    for proj in user.projects or []:
        if not isinstance(proj, dict):
            continue
        proj_name = str(proj.get("title") or proj.get("name") or "").strip()
        proj_desc = str(proj.get("description") or "").strip()
        proj_techs = [
            str(t).strip() for t in (proj.get("technologies") or []) if str(t).strip()
        ]
        hit = False
        for tech in proj_techs:
            if combined_target_lower.strip() and _phrase_in_text(
                tech, combined_target_lower
            ):
                project_tech_matches.add(tech)
                hit = True
        proj_tokens = _tokenize(f"{proj_name} {proj_desc}")
        desc_tokens = _tokenize(f"{startup_desc} {startup_industry} {founder_bio}")
        overlap_terms = proj_tokens & desc_tokens
        if len(overlap_terms) >= 2:
            project_keyword_hits.update(list(overlap_terms)[:3])
            hit = True
        if hit and proj_name:
            matched_projects.append(proj_name)

    if user.projects and (project_tech_matches or project_keyword_hits):
        raw_proj = (len(project_tech_matches) * 25.0) + (
            len(project_keyword_hits) * 15.0
        )
        project_score = min(100.0, raw_proj)
        proj_label = ", ".join(matched_projects[:3]) if matched_projects else "your projects"
        reasons.append(
            f"Project work ({proj_label}) aligns with {startup.name}'s technology or product domain."
        )
    else:
        project_score = 0.0

    # 5) Career goal relevance (10%)
    user_roles = [r.strip() for r in (user.target_roles or []) if r.strip()]
    user_locations = [loc.strip() for loc in (user.target_locations or []) if loc.strip()]
    goal_tokens = _tokenize(user.career_goals)
    startup_full_tokens = _tokenize(f"{startup_industry} {startup_desc} {founder_bio}")

    career_score = 0.0
    location_matched = False
    if startup_location and user_locations:
        for loc in user_locations:
            if loc.lower() in startup_location.lower() or startup_location.lower() in loc.lower():
                location_matched = True
                career_score += 40.0
                reasons.append(
                    f"{startup.name}'s location ({startup_location}) matches your preferred location ({loc})."
                )
                break

    role_or_goal_hits = sorted(goal_tokens & startup_full_tokens)
    if role_or_goal_hits:
        career_score += min(45.0, len(role_or_goal_hits) * 15.0)
        reasons.append(
            f"Your career goals align with {startup.name} around {', '.join(role_or_goal_hits[:4])}."
        )

    if user_roles and startup_desc:
        # Check if startup description/domain mentions role focus (e.g., engineering, ai, product, growth)
        role_tokens = _tokenize(" ".join(user_roles))
        role_hits = role_tokens & _tokenize(f"{startup_desc} {founder_designation}")
        if role_hits and not role_or_goal_hits:
            career_score += 25.0
        elif not role_hits and not location_matched and startup_desc:
            career_score += 0.0

    career_score = min(100.0, career_score)

    # Compute weighted rule score
    weighted_industry = industry_score * weights.industry_interest
    weighted_skills = skill_score * weights.technical_skills
    weighted_edu_exp = edu_exp_score * weights.education_experience
    weighted_projects = project_score * weights.project_domain
    weighted_goals = career_score * weights.career_goals

    rule_score = round(
        weighted_industry
        + weighted_skills
        + weighted_edu_exp
        + weighted_projects
        + weighted_goals,
        2,
    )

    # Combine with semantic similarity safely (never inflate sparse records)
    semantic_used = semantic_similarity is not None
    if semantic_similarity is not None:
        # Cap semantic boost when structured evidence is missing or contradictory
        bounded_semantic = min(semantic_similarity, rule_score + 20.0) * max(
            0.25, evidence_coverage
        )
        final_score = round(
            (weights.rule_blend * rule_score)
            + (weights.semantic_blend * bounded_semantic),
            2,
        )
        if semantic_similarity >= 45.0 and evidence_coverage >= 0.5:
            reasons.append(
                f"Semantic profile similarity is {semantic_similarity:.0f}% based on available profile and startup text."
            )
    else:
        final_score = rule_score

    final_score = max(0.0, min(100.0, final_score))

    insufficient_evidence = evidence_coverage < 0.5 or not reasons
    if evidence_coverage < 0.5:
        reasons.append(
            "Limited startup or founder enrichment data is available; enrich missing fields for a stronger signal."
        )
    elif not reasons:
        reasons.append(
            "No direct overlap was detected between your saved profile and the currently recorded startup/founder details."
        )

    breakdown = {
        "model_version": weights.model_version,
        "semantic_model": semantic_model_name if semantic_used else None,
        "semantic_used": semantic_used,
        "rule_score": rule_score,
        "semantic_score": semantic_similarity,
        "final_score": final_score,
        "evidence_coverage": round(evidence_coverage, 2),
        "insufficient_evidence": insufficient_evidence,
        "matched_skills": matched_skills,
        "matched_interests": matched_interests,
        "matched_industries": matched_industries,
        "matched_projects": matched_projects,
        "shared_institutions": shared_institutions,
        "shared_companies": shared_companies,
        "factors": {
            "industry_interest": {
                "label": "Industry & Interest Similarity",
                "weight": weights.industry_interest,
                "score": round(industry_score, 2),
                "weighted_score": round(weighted_industry, 2),
            },
            "technical_skills": {
                "label": "Technical Skill Overlap",
                "weight": weights.technical_skills,
                "score": round(skill_score, 2),
                "weighted_score": round(weighted_skills, 2),
            },
            "education_experience": {
                "label": "Education & Experience Relevance",
                "weight": weights.education_experience,
                "score": round(edu_exp_score, 2),
                "weighted_score": round(weighted_edu_exp, 2),
            },
            "project_domain": {
                "label": "Project & Domain Similarity",
                "weight": weights.project_domain,
                "score": round(project_score, 2),
                "weighted_score": round(weighted_projects, 2),
            },
            "career_goals": {
                "label": "Career Goal Relevance",
                "weight": weights.career_goals,
                "score": round(career_score, 2),
                "weighted_score": round(weighted_goals, 2),
            },
        },
    }

    return MatchEvaluation(
        score=final_score,
        match_reasons=reasons,
        score_breakdown=breakdown,
    )
