"""Section 3 — Project Tracker: Program, Milestone, BoardColumn, EngagementPhaseGate.

Revision ID: 0012
Revises: 0011
"""
import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "programs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("client", sa.String(200), nullable=False),
        sa.Column("okr", sa.Text, nullable=False),
        sa.Column("budget", sa.Float, nullable=False),
        sa.Column("start_date", sa.Date, nullable=False),
        sa.Column("end_date", sa.Date, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_programs_client", "programs", ["client"])

    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        op.execute("ALTER TABLE engagements ADD COLUMN program_id INTEGER")
        op.create_index("ix_engagements_program_id", "engagements", ["program_id"])
    else:
        with op.batch_alter_table("engagements") as batch_op:
            batch_op.add_column(sa.Column("program_id", sa.Integer, nullable=True))
            batch_op.create_index("ix_engagements_program_id", ["program_id"])

    op.create_table(
        "milestones",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("phase", sa.String(32), nullable=False),
        sa.Column("start_date", sa.Date, nullable=False),
        sa.Column("end_date", sa.Date, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("depends_on_id", sa.Integer, sa.ForeignKey("milestones.id", ondelete="SET NULL"), nullable=True),
        sa.Column("owner_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("gate_required", sa.Boolean, nullable=False),
        sa.Column("gate_approved", sa.Boolean, nullable=False),
        sa.Column("gate_approved_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("gate_approved_at", sa.DateTime, nullable=True),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_milestones_engagement_id", "milestones", ["engagement_id"])
    op.create_index("ix_milestones_status", "milestones", ["status"])
    op.create_index("ix_milestones_engagement_status", "milestones", ["engagement_id", "status"])

    op.create_table(
        "board_columns",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("wip_limit", sa.Integer, nullable=False),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("swimlane_role", sa.String(32), nullable=False),
        sa.Column("swimlane_asset", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_board_columns_engagement", "board_columns", ["engagement_id"])
    op.create_index("ix_milestones_depends_on_id", "milestones", ["depends_on_id"])
    op.create_index("ix_programs_status", "programs", ["status"])

    op.create_table(
        "engagement_phase_gates",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("phase", sa.String(32), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("approved_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("approved_at", sa.DateTime, nullable=True),
        sa.Column("block_reason", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
        sa.UniqueConstraint("engagement_id", "phase", name="uq_engagement_phase_gates_engagement_phase"),
    )
    op.create_index("ix_engagement_phase_gates_engagement_id", "engagement_phase_gates", ["engagement_id"])
    op.create_index("ix_engagement_phase_gates_status", "engagement_phase_gates", ["status"])


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        op.execute("DROP INDEX IF EXISTS ix_engagements_program_id")
        op.execute("ALTER TABLE engagements DROP COLUMN program_id")
    else:
        with op.batch_alter_table("engagements") as batch_op:
            batch_op.drop_constraint("fk_engagements_program_id", type_="foreignkey")
            batch_op.drop_index("ix_engagements_program_id")
            batch_op.drop_column("program_id")
    op.drop_table("engagement_phase_gates")
    op.drop_table("board_columns")
    op.drop_table("milestones")
    op.drop_table("programs")
