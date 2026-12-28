"""Section 2 — MoM & Governance: MoM Template, Meeting Schedule, Digital Signature MoM.

Revision ID: 0011
Revises: 0010
"""
import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add digital signature columns to moms table
    with op.batch_alter_table("moms") as batch_op:
        batch_op.add_column(sa.Column("pm_approved_by_id", sa.Integer, nullable=True))
        batch_op.add_column(sa.Column("pm_approved_at", sa.DateTime, nullable=True))
        batch_op.add_column(sa.Column("client_approved_by_id", sa.Integer, nullable=True))
        batch_op.add_column(sa.Column("client_approved_at", sa.DateTime, nullable=True))
        batch_op.add_column(sa.Column("signature_hash", sa.String(64), nullable=False, server_default=""))
        batch_op.create_foreign_key(
            "fk_moms_pm_approved_by_id", "users", ["pm_approved_by_id"], ["id"]
        )
        batch_op.create_foreign_key(
            "fk_moms_client_approved_by_id", "users", ["client_approved_by_id"], ["id"]
        )

    op.create_table(
        "mom_templates",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("placeholders", sa.Text, nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
        sa.UniqueConstraint("name", "version", name="uq_mom_template_name_version"),
    )
    op.create_index("ix_mom_templates_engagement_id", "mom_templates", ["engagement_id"])
    op.create_index("ix_mom_templates_status", "mom_templates", ["status"])

    op.create_table(
        "meeting_schedules",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("meeting_type", sa.String(32), nullable=False),
        sa.Column("schedule_cron", sa.String(100), nullable=False),
        sa.Column("next_meeting_date", sa.Date, nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_meeting_schedules_engagement_id", "meeting_schedules", ["engagement_id"])
    op.create_index("ix_meeting_schedules_meeting_type", "meeting_schedules", ["meeting_type"])
    op.create_index("ix_meeting_schedules_is_active", "meeting_schedules", ["is_active"])


def downgrade() -> None:
    op.drop_table("meeting_schedules")
    op.drop_table("mom_templates")
    with op.batch_alter_table("moms") as batch_op:
        batch_op.drop_constraint("fk_moms_client_approved_by_id", type_="foreignkey")
        batch_op.drop_constraint("fk_moms_pm_approved_by_id", type_="foreignkey")
        batch_op.drop_column("signature_hash")
        batch_op.drop_column("client_approved_at")
        batch_op.drop_column("client_approved_by_id")
        batch_op.drop_column("pm_approved_at")
        batch_op.drop_column("pm_approved_by_id")
