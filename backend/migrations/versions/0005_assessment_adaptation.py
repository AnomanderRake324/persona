"""Pin the questionnaire language and optional adaptation digest."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("assessments", sa.Column("language", sa.String(2), server_default="en", nullable=False))
    op.add_column("assessments", sa.Column("adaptation_sha256", sa.String(64)))


def downgrade():
    op.drop_column("assessments", "adaptation_sha256")
    op.drop_column("assessments", "language")
