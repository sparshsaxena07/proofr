"""Prevent an approved draft from being sent more than once."""

from collections.abc import Sequence

from alembic import op


revision: str = "20261208_0008"
down_revision: str | None = "20261208_0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "uq_outreach_generated_email_id",
        "outreach",
        ["generated_email_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("uq_outreach_generated_email_id", table_name="outreach")
