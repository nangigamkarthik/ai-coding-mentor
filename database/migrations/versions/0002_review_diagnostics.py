"""Store review conflicts and specialist outcomes."""
from alembic import op
import sqlalchemy as sa

revision = "0002_review_diagnostics"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("reviews", sa.Column("diagnostics", sa.JSON(), nullable=True))
    op.create_table(
        "github_review_jobs",
        sa.Column("id", sa.String(100), primary_key=True),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, index=True),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False, index=True),
    )


def downgrade():
    op.drop_table("github_review_jobs")
    op.drop_column("reviews", "diagnostics")
