"""Add webhook delivery lease and due-delivery index."""

from alembic import op
import sqlalchemy as sa

revision = "b71c4e9a203f"
down_revision = "8a41c2d9e710"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "webhook_deliveries",
        sa.Column("claimed_at", sa.Double(), nullable=True),
    )
    op.create_index(
        "ix_webhook_deliveries_due",
        "webhook_deliveries",
        ["status", "next_attempt_at"],
    )


def downgrade():
    op.drop_index(
        "ix_webhook_deliveries_due",
        table_name="webhook_deliveries",
    )
    op.drop_column("webhook_deliveries", "claimed_at")
