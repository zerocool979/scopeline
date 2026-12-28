"""Section 8 & 9 — Notifications & Inbox, Finding & Evidence (pendalaman).

Revision ID: 0016
Revises: 0015
"""
import sqlalchemy as sa
from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- Section 8: Notifications & Inbox ---

    op.create_table(
        "notification_preferences",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(24), nullable=False),
        sa.Column("channel", sa.String(24), nullable=False),
        sa.Column("enabled", sa.Boolean, nullable=False),
        sa.Column("dnd_start", sa.String(5), nullable=False),
        sa.Column("dnd_end", sa.String(5), nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_notification_preferences_user", "notification_preferences", ["user_id"])

    op.create_table(
        "notification_digests",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("digest_type", sa.String(16), nullable=False),
        sa.Column("digest_date", sa.Date, nullable=False),
        sa.Column("notification_count", sa.Integer, nullable=False),
        sa.Column("sent_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_notification_digests_user_date", "notification_digests", ["user_id", "digest_date"])

    op.create_table(
        "notification_escalations",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("notification_id", sa.Integer, sa.ForeignKey("notifications.id", ondelete="CASCADE"), nullable=False),
        sa.Column("escalation_level", sa.Integer, nullable=False),
        sa.Column("escalated_at", sa.DateTime, nullable=True),
        sa.Column("resolved_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_notification_escalations_notification", "notification_escalations", ["notification_id"])

    # --- Section 9: Finding & Evidence ---

    # Add PoC fields to findings table
    op.add_column("findings", sa.Column("poc_steps", sa.Text, nullable=False, server_default=""))
    op.add_column("findings", sa.Column("poc_request", sa.Text, nullable=False, server_default=""))
    op.add_column("findings", sa.Column("poc_response", sa.Text, nullable=False, server_default=""))
    op.add_column("findings", sa.Column("poc_screenshot", sa.String(500), nullable=False, server_default=""))
    op.add_column("findings", sa.Column("poc_video", sa.String(500), nullable=False, server_default=""))

    op.create_table(
        "severity_overrides",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("finding_id", sa.Integer, sa.ForeignKey("findings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("original_severity", sa.String(12), nullable=False),
        sa.Column("overridden_severity", sa.String(12), nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("override_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("override_at", sa.DateTime, nullable=True),
        sa.Column("expiry_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_severity_overrides_finding", "severity_overrides", ["finding_id"])

    op.create_table(
        "finding_duplicates",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("finding_id", sa.Integer, sa.ForeignKey("findings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("duplicate_of_id", sa.Integer, sa.ForeignKey("findings.id", ondelete="SET NULL"), nullable=True),
        sa.Column("action", sa.String(16), nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("merged_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("merged_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_finding_duplicates_finding", "finding_duplicates", ["finding_id"])
    op.create_index("ix_finding_duplicates_duplicate_of", "finding_duplicates", ["duplicate_of_id"])

    op.create_table(
        "finding_relations",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_finding_id", sa.Integer, sa.ForeignKey("findings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_finding_id", sa.Integer, sa.ForeignKey("findings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("relation_type", sa.String(32), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_finding_relations_engagement", "finding_relations", ["engagement_id"])
    op.create_index("ix_finding_relations_source", "finding_relations", ["source_finding_id"])
    op.create_index("ix_finding_relations_target", "finding_relations", ["target_finding_id"])

    op.create_table(
        "evidence_vaults",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("evidence_id", sa.Integer, sa.ForeignKey("evidence.id", ondelete="CASCADE"), nullable=False),
        sa.Column("checksum_sha256", sa.String(64), nullable=False),
        sa.Column("thumbnail_path", sa.String(500), nullable=False),
        sa.Column("preview_path", sa.String(500), nullable=False),
        sa.Column("virus_scan_result", sa.String(32), nullable=False),
        sa.Column("virus_scan_at", sa.DateTime, nullable=True),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("retention_days", sa.Integer, nullable=False),
        sa.Column("download_count", sa.Integer, nullable=False),
        sa.Column("last_downloaded_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_evidence_vaults_evidence", "evidence_vaults", ["evidence_id"])


def downgrade() -> None:
    op.drop_index("ix_evidence_vaults_evidence")
    op.drop_table("evidence_vaults")

    op.drop_index("ix_finding_relations_target")
    op.drop_index("ix_finding_relations_source")
    op.drop_index("ix_finding_relations_engagement")
    op.drop_table("finding_relations")

    op.drop_index("ix_finding_duplicates_duplicate_of")
    op.drop_index("ix_finding_duplicates_finding")
    op.drop_table("finding_duplicates")

    op.drop_index("ix_severity_overrides_finding")
    op.drop_table("severity_overrides")

    op.drop_column("findings", "poc_video")
    op.drop_column("findings", "poc_screenshot")
    op.drop_column("findings", "poc_response")
    op.drop_column("findings", "poc_request")
    op.drop_column("findings", "poc_steps")

    op.drop_index("ix_notification_escalations_notification")
    op.drop_table("notification_escalations")

    op.drop_index("ix_notification_digests_user_date")
    op.drop_table("notification_digests")

    op.drop_index("ix_notification_preferences_user")
    op.drop_table("notification_preferences")
