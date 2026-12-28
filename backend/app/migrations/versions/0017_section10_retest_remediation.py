"""Section 10 — Retest & Remediation: Remediation Ticket, Retest Round Planner,
Fix Verification Matrix, Regression Check."""
import sqlalchemy as sa
from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Remediation Ticket - linked to Finding
    op.create_table(
        "remediation_tickets",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("finding_id", sa.Integer, sa.ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("ticket_id", sa.Integer, sa.ForeignKey("tickets.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text, default="", nullable=False),
        sa.Column("status", sa.String(16), nullable=False, index=True),  # open, in_progress, fixed, verified, rejected
        sa.Column("assignee_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("due_date", sa.Date, nullable=True),
        sa.Column("created_at", sa.DateTime, default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index("ix_remediation_tickets_engagement_id", "remediation_tickets", ["engagement_id"])

    op.create_table(
        "remediation_rounds",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("remediation_ticket_id", sa.Integer, sa.ForeignKey("remediation_tickets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("round_no", sa.Integer, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),  # scheduled, in_progress, completed, failed
        sa.Column("tester_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("scheduled_at", sa.DateTime, nullable=True),
        sa.Column("tested_at", sa.DateTime, nullable=True),
        sa.Column("notes", sa.Text, default="", nullable=False),
        sa.Column("created_at", sa.DateTime, default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index("ix_remediation_rounds_ticket_id", "remediation_rounds", ["remediation_ticket_id"])

    op.create_table(
        "fix_verification_matrix",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("finding_id", sa.Integer, sa.ForeignKey("findings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("round_no", sa.Integer, nullable=False),
        sa.Column("status", sa.String(16), nullable=False, index=True),  # open, fixed, verified, regression
        sa.Column("verified_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("verified_at", sa.DateTime, nullable=True),
        sa.Column("notes", sa.Text, default="", nullable=False),
        sa.Column("created_at", sa.DateTime, default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index("ix_fix_verification_engagement_id", "fix_verification_matrix", ["engagement_id"])
    op.create_index("ix_fixing_matrix_finding_id", "fix_verification_matrix", ["finding_id"])

    op.create_table(
        "regression_checks",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("finding_id", sa.Integer, sa.ForeignKey("findings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("retest_round_id", sa.Integer, sa.ForeignKey("retests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("round_no", sa.Integer, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),  # passed, failed, regression_detected
        sa.Column("tested_at", sa.DateTime, nullable=False),
        sa.Column("tester_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("notes", sa.Text, default="", nullable=False),
        sa.Column("created_at", sa.DateTime, default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_regression_checks_finding_id", "regression_checks", ["finding_id"])
    op.create_index("ix_regression_checks_retest_id", "regression_checks", ["retest_round_id"])


def downgrade() -> None:
    op.drop_index("ix_regression_checks_retest_id")
    op.drop_index("ix_regression_checks_finding_id")
    op.drop_table("regression_checks")

    op.drop_index("ix_fixing_matrix_finding_id")
    op.drop_index("ix_fix_verification_engagement_id")
    op.drop_table("fix_verification_matrix")

    op.drop_index("ix_remediation_rounds_ticket_id")
    op.drop_table("remediation_rounds")

    op.drop_index("ix_remediation_tickets_engagement_id")
    op.drop_table("remediation_tickets")
