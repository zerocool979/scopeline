"""Proposed feature 3 — Client final report download links."""
import sqlalchemy as sa
from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "report_share_links",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("report_kind", sa.String(16), nullable=False),
        sa.Column("token", sa.String(64), nullable=False),
        sa.Column("access_code_hash", sa.String(128), nullable=False),
        sa.Column("approval_fingerprint", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime, nullable=False),
        sa.Column("max_downloads", sa.Integer, nullable=False),
        sa.Column("download_count", sa.Integer, nullable=False),
        sa.Column("revoked_at", sa.DateTime, nullable=True),
        sa.Column("last_downloaded_at", sa.DateTime, nullable=True),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_report_share_links_engagement_id", "report_share_links", ["engagement_id"])
    op.create_index("ix_report_share_links_engagement_kind", "report_share_links",
                    ["engagement_id", "report_kind"])
    op.create_index("ix_report_share_links_token", "report_share_links", ["token"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_report_share_links_token", table_name="report_share_links")
    op.drop_index("ix_report_share_links_engagement_kind", table_name="report_share_links")
    op.drop_index("ix_report_share_links_engagement_id", table_name="report_share_links")
    op.drop_table("report_share_links")
