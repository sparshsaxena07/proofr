"""Add company_linkedin_url to startups and update research_status workflow constraint.

Revision ID: 20261206_0002
Revises: bd72efa58bd3
Create Date: 2026-12-06 16:05:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261206_0002"
down_revision: str | None = "bd72efa58bd3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "startups",
        sa.Column("company_linkedin_url", sa.String(length=512), nullable=True),
    )
    op.add_column(
        "startups",
        sa.Column(
            "normalized_company_linkedin_url", sa.String(length=512), nullable=True
        ),
    )
    op.create_index(
        "uq_startups_normalized_company_linkedin_url",
        "startups",
        ["normalized_company_linkedin_url"],
        unique=True,
        postgresql_where=sa.text("normalized_company_linkedin_url IS NOT NULL"),
    )

    op.execute(
        "UPDATE startups SET research_status = 'completed' "
        "WHERE research_status IN ('researched', 'verified')"
    )
    op.execute(
        "UPDATE founders SET research_status = 'completed' "
        "WHERE research_status IN ('researched', 'verified')"
    )

    op.drop_constraint(
        op.f("ck_startups_research_status_valid"), "startups", type_="check"
    )
    op.create_check_constraint(
        op.f("ck_startups_research_status_valid"),
        "startups",
        "research_status IN ('pending', 'in_progress', 'completed', 'needs_review')",
    )

    op.drop_constraint(
        op.f("ck_founders_research_status_valid"), "founders", type_="check"
    )
    op.create_check_constraint(
        op.f("ck_founders_research_status_valid"),
        "founders",
        "research_status IN ('pending', 'in_progress', 'completed', 'needs_review')",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_founders_research_status_valid"), "founders", type_="check"
    )
    op.create_check_constraint(
        op.f("ck_founders_research_status_valid"),
        "founders",
        "research_status IN ('pending', 'in_progress', 'researched', 'verified', 'needs_review')",
    )

    op.drop_constraint(
        op.f("ck_startups_research_status_valid"), "startups", type_="check"
    )
    op.create_check_constraint(
        op.f("ck_startups_research_status_valid"),
        "startups",
        "research_status IN ('pending', 'in_progress', 'researched', 'verified', 'needs_review')",
    )

    op.drop_index(
        "uq_startups_normalized_company_linkedin_url",
        table_name="startups",
        postgresql_where=sa.text("normalized_company_linkedin_url IS NOT NULL"),
    )
    op.drop_column("startups", "normalized_company_linkedin_url")
    op.drop_column("startups", "company_linkedin_url")
