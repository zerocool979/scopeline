"""Tahap 6: on-call shifts dan riwayat penugasan."""
import sqlalchemy as sa
from alembic import op

revision = "0023"
down_revision = "0022"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "oncall_shifts",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("role_label", sa.String(64), nullable=False, server_default=""),
        sa.Column("start_at", sa.DateTime, nullable=False),
        sa.Column("end_at", sa.DateTime, nullable=True),
        sa.Column("note", sa.Text, nullable=False, server_default=""),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_oncall_shifts_engagement_id", "oncall_shifts", ["engagement_id"])
    op.create_index("ix_oncall_shifts_user_id", "oncall_shifts", ["user_id"])
    op.create_index("ix_oncall_shifts_engagement_start", "oncall_shifts", ["engagement_id", "start_at"])

    op.create_table(
        "assignment_histories",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("assignment_id", sa.Integer, nullable=False),
        sa.Column("assignable_type", sa.String(24), nullable=False),
        sa.Column("assignable_id", sa.Integer, nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("from_assignee_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("to_assignee_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("actor_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("handover_note", sa.Text, nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_assignment_histories_engagement_id", "assignment_histories", ["engagement_id"])
    op.create_index("ix_assignment_histories_assignment_id", "assignment_histories", ["assignment_id"])
    op.create_index("ix_assignment_histories_engagement", "assignment_histories", ["engagement_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_assignment_histories_engagement", table_name="assignment_histories")
    op.drop_index("ix_assignment_histories_assignment_id", table_name="assignment_histories")
    op.drop_index("ix_assignment_histories_engagement_id", table_name="assignment_histories")
    op.drop_table("assignment_histories")
    op.drop_index("ix_oncall_shifts_engagement_start", table_name="oncall_shifts")
    op.drop_index("ix_oncall_shifts_user_id", table_name="oncall_shifts")
    op.drop_index("ix_oncall_shifts_engagement_id", table_name="oncall_shifts")
    op.drop_table("oncall_shifts")
