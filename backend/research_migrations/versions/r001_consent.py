"""Isolated optional research contributions."""

import sqlalchemy as sa
from alembic import op

revision = "r001"
down_revision = None


def upgrade():
    op.create_table(
        "contributions",
        sa.Column("withdrawal_digest", sa.String(64), primary_key=True),
        sa.Column("protocol", sa.String(40), nullable=False),
        sa.Column("instrument", sa.String(40), nullable=False),
        sa.Column("instrument_version", sa.String(20), nullable=False),
        sa.Column("instrument_sha256", sa.String(64), nullable=False),
        sa.Column("item_responses", sa.JSON(), nullable=False),
    )


def downgrade():
    op.drop_table("contributions")
