"""Section 1 — Scope Baseline & Change Control, Asset Inventory, RoE Machine-Readable, Stakeholder/RACI.

Revision ID: 0010
Revises: 0009
"""
import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "change_requests",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("scope_before", sa.Text, nullable=False),
        sa.Column("scope_after", sa.Text, nullable=False),
        sa.Column("roe_before", sa.Text, nullable=False),
        sa.Column("roe_after", sa.Text, nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("requested_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("approved_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("approved_at", sa.DateTime, nullable=True),
        sa.Column("rejection_reason", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_change_requests_engagement_id", "change_requests", ["engagement_id"])
    op.create_index("ix_change_requests_status", "change_requests", ["status"])
    op.create_index("ix_change_requests_engagement_status", "change_requests", ["engagement_id", "status"])

    op.create_table(
        "assets",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("asset_type", sa.String(32), nullable=False),
        sa.Column("value", sa.String(500), nullable=False),
        sa.Column("in_scope", sa.Boolean, nullable=False),
        sa.Column("owner_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("environment", sa.String(32), nullable=False),
        sa.Column("criticality", sa.String(16), nullable=False),
        sa.Column("last_tested", sa.Date, nullable=True),
        sa.Column("linked_finding_id", sa.Integer, sa.ForeignKey("findings.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_assets_engagement_id", "assets", ["engagement_id"])
    op.create_index("ix_assets_engagement_in_scope", "assets", ["engagement_id", "in_scope"])

    op.create_table(
        "roe_rules",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("active_hours", sa.Text, nullable=False),
        sa.Column("ip_allowlist", sa.Text, nullable=False),
        sa.Column("prohibited_targets", sa.Text, nullable=False),
        sa.Column("auto_enforcement", sa.Boolean, nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_roe_rules_engagement_id", "roe_rules", ["engagement_id"])
    op.create_index("ix_roe_rules_engagement", "roe_rules", ["engagement_id"])

    op.create_table(
        "stakeholders",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("role", sa.String(32), nullable=False),
        sa.Column("raci", sa.String(16), nullable=False),
        sa.Column("email", sa.String(200), nullable=False),
        sa.Column("phone", sa.String(50), nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_stakeholders_engagement_id", "stakeholders", ["engagement_id"])
    op.create_index("ix_stakeholders_engagement_role", "stakeholders", ["engagement_id", "role"])


def downgrade() -> None:
    op.drop_table("stakeholders")
    op.drop_table("roe_rules")
    op.drop_table("assets")
    op.drop_table("change_requests")
