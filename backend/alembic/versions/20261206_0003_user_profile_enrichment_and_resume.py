"""Add education, experience, projects, interests, career_goals, and resume metadata to user_profiles.

Revision ID: 20261206_0003
Revises: 20261206_0002
Create Date: 2026-12-06 23:55:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261206_0003"
down_revision: str | None = "20261206_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "user_profiles",
        sa.Column("phone", sa.String(length=40), nullable=True),
    )
    op.add_column(
        "user_profiles",
        sa.Column(
            "education",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.add_column(
        "user_profiles",
        sa.Column(
            "experience",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.add_column(
        "user_profiles",
        sa.Column(
            "projects",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.add_column(
        "user_profiles",
        sa.Column(
            "certifications",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.add_column(
        "user_profiles",
        sa.Column(
            "interests",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.add_column(
        "user_profiles",
        sa.Column("career_goals", sa.Text(), nullable=True),
    )
    op.add_column(
        "user_profiles",
        sa.Column("resume_original_filename", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "user_profiles",
        sa.Column("resume_stored_filename", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "user_profiles",
        sa.Column("resume_content_type", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "user_profiles",
        sa.Column("resume_size_bytes", sa.Integer(), nullable=True),
    )
    op.add_column(
        "user_profiles",
        sa.Column("resume_uploaded_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("user_profiles", "resume_uploaded_at")
    op.drop_column("user_profiles", "resume_size_bytes")
    op.drop_column("user_profiles", "resume_content_type")
    op.drop_column("user_profiles", "resume_stored_filename")
    op.drop_column("user_profiles", "resume_original_filename")
    op.drop_column("user_profiles", "career_goals")
    op.drop_column("user_profiles", "interests")
    op.drop_column("user_profiles", "certifications")
    op.drop_column("user_profiles", "projects")
    op.drop_column("user_profiles", "experience")
    op.drop_column("user_profiles", "education")
    op.drop_column("user_profiles", "phone")
