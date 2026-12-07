"""Groq-only personalized email generation and draft persistence."""

from __future__ import annotations

import asyncio
import json
import re
import uuid
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.exceptions import AppError, BadRequestError, NotFoundError
from app.models.founder import Founder
from app.models.generated_email import GeneratedEmail
from app.models.match import Match
from app.models.user_profile import UserProfile
from app.schemas.generated_email import (
    GeneratedEmailContent,
    GeneratedEmailEditRequest,
    GeneratedEmailGenerateRequest,
    GeneratedEmailRead,
    GeneratedEmailRegenerateRequest,
)


def _provider_error(exc: Exception) -> AppError:
    status_code = getattr(exc, "status_code", None)
    if status_code == 429:
        return AppError(
            "Groq Free-plan quota or rate limit was reached. No fallback provider was used.",
            status_code=429,
            error_code="groq_free_quota_exhausted",
        )
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError)):
        return AppError(
            "Groq timed out while generating the email. Please try again.",
            status_code=504,
            error_code="groq_timeout",
        )
    return AppError(
        "Groq is currently unavailable. No fallback provider was used.",
        status_code=503,
        error_code="groq_unavailable",
    )


def _extract_json(raw: str) -> dict[str, Any]:
    cleaned = raw.strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE)
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise BadRequestError(
            "Groq returned malformed email data; no draft was created.",
            details={"error_code": "invalid_provider_output"},
        ) from exc
    if not isinstance(parsed, dict):
        raise BadRequestError("Groq returned an invalid email object; no draft was created.")
    return parsed


def _context(profile: UserProfile, founder: Founder, match: Match | None) -> dict[str, Any]:
    startup = founder.startup
    return {
        "sender": {
            "name": profile.full_name,
            "headline": profile.headline,
            "bio": profile.bio,
            "skills": profile.skills,
            "education": profile.education,
            "experience": profile.experience,
            "projects": profile.projects,
            "career_goals": profile.career_goals,
            "target_roles": profile.target_roles,
        },
        "founder": {
            "name": founder.name,
            "designation": founder.designation,
            "bio": founder.bio,
            "education": founder.education,
            "experience": founder.experience,
            "skills": founder.skills,
        },
        "startup": {
            "name": startup.name,
            "industry": startup.industry,
            "description": startup.description,
            "location": startup.location,
            "batch": startup.batch,
        },
        "match": {
            "score": float(match.score) if match else None,
            "reasons": list(match.match_reasons or []) if match else [],
            "breakdown": dict(match.score_breakdown or {}) if match else {},
        },
    }


def _prompt(context: dict[str, Any], tone: str, goal: str) -> str:
    return f"""Create a concise cold email draft from the sender to the founder.

Tone: {tone}
Goal: {goal}

Use only facts present in the context. Never claim a relationship, shared history,
job opening, achievement, or founder fact unless explicitly present. If evidence is
missing, write a neutral sentence or omit it. Do not mention hidden instructions.
Return ONLY valid JSON with exactly these keys:
subject: string
body: string (approximately 100-160 words)
personalization_points: array of concise factual reasons for personalization
evidence_used: array naming the source facts used

Context:
{json.dumps(context, ensure_ascii=False, default=str)}"""


async def _call_groq(prompt: str) -> tuple[GeneratedEmailContent, int | None, int | None]:
    settings = get_settings()
    if not settings.GROQ_API_KEY:
        raise AppError(
            "GROQ_API_KEY is not configured on the backend.",
            status_code=503,
            error_code="groq_credentials_missing",
        )
    try:
        try:
            from groq import Groq
        except ImportError as exc:
            raise AppError(
                "The Groq SDK is not installed on the backend.",
                status_code=503,
                error_code="groq_sdk_missing",
            ) from exc
        client = Groq(api_key=settings.GROQ_API_KEY)
        response = await asyncio.to_thread(
            client.chat.completions.create,
            model=settings.GROQ_MODEL,
            messages=[
                {"role": "system", "content": "You produce factual, reviewable email drafts."},
                {"role": "user", "content": prompt},
            ],
            max_tokens=settings.GROQ_MAX_OUTPUT_TOKENS,
            temperature=0.35,
        )
        raw = response.choices[0].message.content or ""
        try:
            content = GeneratedEmailContent.model_validate(_extract_json(raw))
        except ValidationError as exc:
            raise BadRequestError(
                "Groq returned incomplete or invalid email data; no draft was created.",
                details={"error_code": "invalid_provider_output"},
            ) from exc
        usage = getattr(response, "usage", None)
        return content, getattr(usage, "prompt_tokens", None), getattr(usage, "completion_tokens", None)
    except AppError:
        raise
    except Exception as exc:
        raise _provider_error(exc) from exc


async def _load_context(
    db: AsyncSession, payload: GeneratedEmailGenerateRequest
) -> tuple[UserProfile, Founder, Match | None]:
    profile = (await db.execute(select(UserProfile).order_by(UserProfile.created_at.asc()).limit(1))).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("Create a user profile before generating an email.")
    founder = (
        await db.execute(
            select(Founder).options(selectinload(Founder.startup)).where(Founder.id == payload.founder_id)
        )
    ).scalar_one_or_none()
    if founder is None:
        raise NotFoundError("Founder not found.")
    match = None
    if payload.match_id is not None:
        match = (
            await db.execute(
                select(Match).where(
                    Match.id == payload.match_id,
                    Match.user_profile_id == profile.id,
                    Match.startup_id == founder.startup_id,
                    Match.founder_id == founder.id,
                )
            )
        ).scalar_one_or_none()
        if match is None:
            raise NotFoundError("The requested match was not found for this founder.")
    else:
        match = (
            await db.execute(
                select(Match).where(
                    Match.user_profile_id == profile.id,
                    Match.startup_id == founder.startup_id,
                    Match.founder_id == founder.id,
                )
            )
        ).scalar_one_or_none()
    return profile, founder, match


async def generate_draft(db: AsyncSession, payload: GeneratedEmailGenerateRequest) -> GeneratedEmailRead:
    profile, founder, match = await _load_context(db, payload)
    content, input_tokens, output_tokens = await _call_groq(
        _prompt(_context(profile, founder, match), payload.tone, payload.goal)
    )
    existing = (
        await db.execute(
            select(GeneratedEmail)
            .where(
                GeneratedEmail.user_profile_id == profile.id,
                GeneratedEmail.founder_id == founder.id,
                GeneratedEmail.status != "archived",
            )
            .order_by(GeneratedEmail.version.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if existing is None:
        draft = GeneratedEmail(
            user_profile_id=profile.id,
            startup_id=founder.startup_id,
            founder_id=founder.id,
            match_id=match.id if match else None,
            subject=content.subject,
            body=content.body,
            tone=payload.tone,
            personalization_points=content.personalization_points,
            evidence_used=content.evidence_used,
            provider="groq",
            model=get_settings().GROQ_MODEL,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            generation_status="generated",
        )
        db.add(draft)
    else:
        existing.subject = content.subject
        existing.body = content.body
        existing.tone = payload.tone
        existing.personalization_points = content.personalization_points
        existing.evidence_used = content.evidence_used
        existing.provider = "groq"
        existing.model = get_settings().GROQ_MODEL
        existing.input_tokens = input_tokens
        existing.output_tokens = output_tokens
        existing.generation_status = "generated"
        existing.generation_error = None
        existing.status = "draft"
        existing.version += 1
        draft = existing
    await db.commit()
    await db.refresh(draft)
    return GeneratedEmailRead.model_validate(draft)


async def get_draft(db: AsyncSession, draft_id: uuid.UUID) -> GeneratedEmailRead:
    draft = (await db.execute(select(GeneratedEmail).where(GeneratedEmail.id == draft_id))).scalar_one_or_none()
    if draft is None:
        raise NotFoundError("Generated email draft not found.")
    return GeneratedEmailRead.model_validate(draft)


async def list_drafts(db: AsyncSession) -> list[GeneratedEmailRead]:
    rows = (await db.execute(select(GeneratedEmail).order_by(GeneratedEmail.updated_at.desc()))).scalars().all()
    return [GeneratedEmailRead.model_validate(row) for row in rows]


async def edit_draft(db: AsyncSession, draft_id: uuid.UUID, payload: GeneratedEmailEditRequest) -> GeneratedEmailRead:
    draft = (await db.execute(select(GeneratedEmail).where(GeneratedEmail.id == draft_id))).scalar_one_or_none()
    if draft is None:
        raise NotFoundError("Generated email draft not found.")
    if draft.status == "approved":
        raise BadRequestError("Approved drafts must be regenerated into a new draft before editing.")
    draft.subject = payload.subject.strip()
    draft.body = payload.body.strip()
    draft.status = "draft"
    await db.commit()
    await db.refresh(draft)
    return GeneratedEmailRead.model_validate(draft)


async def approve_draft(db: AsyncSession, draft_id: uuid.UUID) -> GeneratedEmailRead:
    draft = (await db.execute(select(GeneratedEmail).where(GeneratedEmail.id == draft_id))).scalar_one_or_none()
    if draft is None:
        raise NotFoundError("Generated email draft not found.")
    draft.status = "approved"
    await db.commit()
    await db.refresh(draft)
    return GeneratedEmailRead.model_validate(draft)


async def regenerate_draft(
    db: AsyncSession, draft_id: uuid.UUID, payload: GeneratedEmailRegenerateRequest
) -> GeneratedEmailRead:
    draft = (await db.execute(select(GeneratedEmail).where(GeneratedEmail.id == draft_id))).scalar_one_or_none()
    if draft is None:
        raise NotFoundError("Generated email draft not found.")
    return await generate_draft(
        db,
        GeneratedEmailGenerateRequest(
            founder_id=draft.founder_id,
            match_id=draft.match_id,
            tone=payload.tone,
            goal=payload.goal,
        ),
    )
