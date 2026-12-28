"""Proposed feature 2 — Tester scheduling, availability, and conflict detection."""
import sqlalchemy as sa
from alembic import op

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tester_unavailability",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("start_date", sa.Date, nullable=False),
        sa.Column("end_date", sa.Date, nullable=False),
        sa.Column("period_type", sa.String(24), nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_tester_unavailability_user_id", "tester_unavailability", ["user_id"])
    op.create_index("ix_tester_unavailability_user_range", "tester_unavailability",
                    ["user_id", "start_date", "end_date"])

    with op.batch_alter_table("engagement_members") as batch:
        batch.add_column(sa.Column("conflict_warning", sa.Boolean, nullable=False, server_default=sa.false()))
        batch.add_column(sa.Column("conflict_override_reason", sa.Text, nullable=False, server_default=""))
        batch.add_column(sa.Column("conflict_details", sa.Text, nullable=False, server_default=""))
        batch.add_column(sa.Column("added_by_id", sa.Integer, nullable=True))
        batch.add_column(sa.Column("added_at", sa.DateTime, nullable=True))
        batch.create_foreign_key(
            "fk_engagement_members_added_by", "users", ["added_by_id"], ["id"]
        )


def downgrade() -> None:
    with op.batch_alter_table("engagement_members") as batch:
        batch.drop_constraint("fk_engagement_members_added_by", type_="foreignkey")
        batch.drop_column("added_at")
        batch.drop_column("added_by_id")
        batch.drop_column("conflict_details")
        batch.drop_column("conflict_override_reason")
        batch.drop_column("conflict_warning")

    op.drop_index("ix_tester_unavailability_user_range", table_name="tester_unavailability")
    op.drop_index("ix_tester_unavailability_user_id", table_name="tester_unavailability")
    op.drop_table("tester_unavailability")
