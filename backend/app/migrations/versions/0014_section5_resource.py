"""Section 5 — Assignment & Resource Management: Skill, UserSkill, Substitution, ApprovalDelegation.

Revision ID: 0014
Revises: 0013
"""
import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "skills",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_skills_name", "skills", ["name"], unique=True)

    op.create_table(
        "user_skills",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("skill_id", sa.Integer, sa.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False),
        sa.Column("proficiency", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.UniqueConstraint("user_id", "skill_id", name="uq_user_skill"),
    )
    op.create_index("ix_user_skills_user_id", "user_skills", ["user_id"])
    op.create_index("ix_user_skills_skill_id", "user_skills", ["skill_id"])

    op.create_table(
        "substitutions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("original_owner_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("substitute_owner_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("assignable_type", sa.String(24), nullable=False),
        sa.Column("assignable_id", sa.Integer, nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("start_at", sa.DateTime, nullable=False),
        sa.Column("end_at", sa.DateTime, nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_substitutions_engagement", "substitutions", ["engagement_id"])
    op.create_index("ix_substitutions_engagement_id", "substitutions", ["engagement_id"])
    op.create_index("ix_substitutions_original_owner_id", "substitutions", ["original_owner_id"])
    op.create_index("ix_substitutions_substitute_owner_id", "substitutions", ["substitute_owner_id"])

    op.create_table(
        "approval_delegations",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("delegator_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("delegatee_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("delegation_type", sa.String(32), nullable=False),
        sa.Column("start_at", sa.DateTime, nullable=False),
        sa.Column("end_at", sa.DateTime, nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_approval_delegations_engagement", "approval_delegations", ["engagement_id"])
    op.create_index("ix_approval_delegations_engagement_id", "approval_delegations", ["engagement_id"])
    op.create_index("ix_approval_delegations_delegator_id", "approval_delegations", ["delegator_id"])
    op.create_index("ix_approval_delegations_delegatee_id", "approval_delegations", ["delegatee_id"])


def downgrade() -> None:
    op.drop_table("approval_delegations")
    op.drop_table("substitutions")
    op.drop_table("user_skills")
    op.drop_table("skills")
