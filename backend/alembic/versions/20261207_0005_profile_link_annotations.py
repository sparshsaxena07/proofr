"""Add structured profile hyperlink destinations."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = "20261207_0005"
down_revision: str | None = "20261207_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("user_profiles", sa.Column("github_url", sa.String(length=512), nullable=True))
    op.add_column("user_profiles", sa.Column("leetcode_url", sa.String(length=512), nullable=True))
    op.add_column("user_profiles", sa.Column("codeforces_url", sa.String(length=512), nullable=True))
    op.add_column(
        "user_profiles",
        sa.Column(
            "other_links",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )


def downgrade() -> None:
    op.drop_column("user_profiles", "other_links")
    op.drop_column("user_profiles", "codeforces_url")
    op.drop_column("user_profiles", "leetcode_url")
    op.drop_column("user_profiles", "github_url")
