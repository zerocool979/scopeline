"""Tahap 9: portal klien nyata (token, acknowledgement, submission klien),
published reports (checksum/imutable), dan branding white-label."""
import sqlalchemy as sa
from alembic import op

revision = "0026"
down_revision = "0025"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("engagements", sa.Column("brand_name", sa.String(120), nullable=False, server_default=""))
    op.add_column("engagements", sa.Column("brand_color", sa.String(16), nullable=False, server_default=""))
    op.add_column("engagements", sa.Column("brand_logo", sa.String(500), nullable=False, server_default=""))

    op.create_table(
        "client_portal_tokens",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("label", sa.String(120), nullable=False, server_default=""),
        sa.Column("kind", sa.String(16), nullable=False, server_default="viewer"),
        sa.Column("scope_findings", sa.Text, nullable=False, server_default=""),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("expires_at", sa.DateTime, nullable=True),
        sa.Column("revoked_at", sa.DateTime, nullable=True),
        sa.Column("last_used_at", sa.DateTime, nullable=True),
    )
    op.create_index("ix_client_portal_tokens_engagement_id", "client_portal_tokens", ["engagement_id"])

    op.create_table(
        "finding_acknowledgments",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("finding_id", sa.Integer, sa.ForeignKey("findings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("portal_token_id", sa.Integer, sa.ForeignKey("client_portal_tokens.id", ondelete="SET NULL"), nullable=True),
        sa.Column("decision", sa.String(16), nullable=False),
        sa.Column("note", sa.Text, nullable=False, server_default=""),
        sa.Column("client_name", sa.String(120), nullable=False, server_default=""),
        sa.Column("valid_until", sa.Date, nullable=True),
        sa.Column("source_hash", sa.String(64), nullable=False, server_default=""),
        sa.Column("acknowledged_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_finding_acknowledgments_finding_id", "finding_acknowledgments", ["finding_id"])

    op.create_table(
        "client_submissions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("portal_token_id", sa.Integer, sa.ForeignKey("client_portal_tokens.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("body", sa.Text, nullable=False, server_default=""),
        sa.Column("kind", sa.String(24), nullable=False, server_default="question"),
        sa.Column("status", sa.String(16), nullable=False, server_default="open"),
        sa.Column("ticket_id", sa.Integer, sa.ForeignKey("tickets.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_client_submissions_engagement_id", "client_submissions", ["engagement_id"])
    op.create_index("ix_client_submissions_status", "client_submissions", ["status"])

    op.create_table(
        "published_reports",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(24), nullable=False),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("checksum_sha256", sa.String(64), nullable=False),
        sa.Column("published_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("published_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_published_reports_engagement_id", "published_reports", ["engagement_id"])


def downgrade() -> None:
    op.drop_index("ix_published_reports_engagement_id", table_name="published_reports")
    op.drop_table("published_reports")
    op.drop_index("ix_client_submissions_status", table_name="client_submissions")
    op.drop_index("ix_client_submissions_engagement_id", table_name="client_submissions")
    op.drop_table("client_submissions")
    op.drop_index("ix_finding_acknowledgments_finding_id", table_name="finding_acknowledgments")
    op.drop_table("finding_acknowledgments")
    op.drop_index("ix_client_portal_tokens_engagement_id", table_name="client_portal_tokens")
    op.drop_table("client_portal_tokens")
    op.drop_column("engagements", "brand_logo")
    op.drop_column("engagements", "brand_color")
    op.drop_column("engagements", "brand_name")
