"""Add provider usage and generation outcome fields to generated emails."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = "20261208_0006"
down_revision: str | None = "20261207_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "generated_emails",
        sa.Column(
            "evidence_used",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column("generated_emails", sa.Column("provider", sa.String(length=50), nullable=True))
    op.add_column("generated_emails", sa.Column("model", sa.String(length=120), nullable=True))
    op.add_column("generated_emails", sa.Column("input_tokens", sa.Integer(), nullable=True))
    op.add_column("generated_emails", sa.Column("output_tokens", sa.Integer(), nullable=True))
    op.add_column(
        "generated_emails",
        sa.Column(
            "generation_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'generated'"),
        ),
    )
    op.add_column("generated_emails", sa.Column("generation_error", sa.Text(), nullable=True))
    op.create_check_constraint(
        "generation_status_valid",
        "generated_emails",
        "generation_status IN ('generated', 'failed')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_generated_emails_generation_status_valid", "generated_emails", type_="check")
    op.drop_column("generated_emails", "generation_error")
    op.drop_column("generated_emails", "generation_status")
    op.drop_column("generated_emails", "output_tokens")
    op.drop_column("generated_emails", "input_tokens")
    op.drop_column("generated_emails", "model")
    op.drop_column("generated_emails", "provider")
    op.drop_column("generated_emails", "evidence_used")
