"""Persist the global and owner-scoped daily provider reservations."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "ai_budget_usage",
        sa.Column("day", sa.String(10), primary_key=True),
        sa.Column("bucket", sa.String(64), primary_key=True),
        sa.Column("calls", sa.Integer(), nullable=False),
        sa.Column("reserved_microusd", sa.Integer(), nullable=False),
    )


def downgrade():
    op.drop_table("ai_budget_usage")
