"""Proposed feature 1 — Scope asset registry and finding target validation."""
import sqlalchemy as sa
from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "scope_assets",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("asset_type", sa.String(16), nullable=False),
        sa.Column("value", sa.String(512), nullable=False),
        sa.Column("in_scope", sa.Boolean, nullable=False),
        sa.Column("notes", sa.Text, nullable=False),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
        sa.UniqueConstraint("engagement_id", "asset_type", "value", name="uq_scope_asset_value"),
    )
    op.create_index("ix_scope_assets_engagement_id", "scope_assets", ["engagement_id"])
    op.create_index("ix_scope_assets_engagement_in_scope", "scope_assets", ["engagement_id", "in_scope"])

    op.create_table(
        "finding_target_assets",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("finding_id", sa.Integer, sa.ForeignKey("findings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scope_asset_id", sa.Integer, sa.ForeignKey("scope_assets.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.UniqueConstraint("finding_id", name="uq_finding_target_asset"),
    )
    op.create_index("ix_finding_target_assets_finding_id", "finding_target_assets", ["finding_id"])
    op.create_index("ix_finding_target_assets_scope_asset_id", "finding_target_assets", ["scope_asset_id"])


def downgrade() -> None:
    op.drop_index("ix_finding_target_assets_scope_asset_id", table_name="finding_target_assets")
    op.drop_index("ix_finding_target_assets_finding_id", table_name="finding_target_assets")
    op.drop_table("finding_target_assets")

    op.drop_index("ix_scope_assets_engagement_in_scope", table_name="scope_assets")
    op.drop_index("ix_scope_assets_engagement_id", table_name="scope_assets")
    op.drop_table("scope_assets")
