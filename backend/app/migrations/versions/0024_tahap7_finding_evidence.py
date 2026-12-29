"""Tahap 7: finding versioning, PoC, custom score, override review, vault logs."""
import sqlalchemy as sa
from alembic import op

revision = "0024"
down_revision = "0023"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("findings", sa.Column("cvss_custom_score", sa.Float, nullable=True))
    op.add_column("findings", sa.Column("cvss_custom_note", sa.String(500), nullable=False, server_default=""))
    op.add_column("findings", sa.Column("status_reason", sa.Text, nullable=False, server_default=""))
    op.add_column("findings", sa.Column("risk_accepted_until", sa.Date, nullable=True))

    op.add_column("finding_templates", sa.Column("standard", sa.String(64), nullable=False, server_default=""))
    op.add_column("finding_templates", sa.Column("standard_ref", sa.String(120), nullable=False, server_default=""))
    op.add_column("finding_templates", sa.Column("category", sa.String(64), nullable=False, server_default=""))
    op.add_column("finding_templates", sa.Column("version", sa.Integer, nullable=False, server_default="1"))
    op.add_column("finding_templates", sa.Column("family_id", sa.Integer, nullable=True))
    op.add_column("finding_templates", sa.Column("is_latest", sa.Boolean, nullable=False, server_default=sa.true()))
    op.add_column("finding_templates", sa.Column("created_at", sa.DateTime, nullable=True))
    with op.batch_alter_table("finding_templates") as batch_op:
        batch_op.add_column(sa.Column("created_by_id", sa.Integer, nullable=True))
        batch_op.create_foreign_key(
            "fk_finding_templates_created_by_id", "users", ["created_by_id"], ["id"]
        )

    op.add_column("severity_overrides", sa.Column("status", sa.String(16), nullable=False, server_default="pending"))
    op.add_column("severity_overrides", sa.Column("approved_at", sa.DateTime, nullable=True))
    op.add_column("severity_overrides", sa.Column("review_note", sa.Text, nullable=False, server_default=""))
    with op.batch_alter_table("severity_overrides") as batch_op:
        batch_op.add_column(sa.Column("approved_by_id", sa.Integer, nullable=True))
        batch_op.create_foreign_key(
            "fk_severity_overrides_approved_by_id", "users", ["approved_by_id"], ["id"]
        )

    op.create_table(
        "evidence_vault_logs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("vault_id", sa.Integer, sa.ForeignKey("evidence_vaults.id", ondelete="CASCADE"), nullable=False),
        sa.Column("evidence_id", sa.Integer, nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("actor_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("detail", sa.String(500), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_evidence_vault_logs_vault_id", "evidence_vault_logs", ["vault_id"])
    op.create_index("ix_evidence_vault_logs_evidence_id", "evidence_vault_logs", ["evidence_id"])


def downgrade() -> None:
    op.drop_index("ix_evidence_vault_logs_evidence_id", table_name="evidence_vault_logs")
    op.drop_index("ix_evidence_vault_logs_vault_id", table_name="evidence_vault_logs")
    op.drop_table("evidence_vault_logs")

    with op.batch_alter_table("severity_overrides") as batch_op:
        batch_op.drop_constraint("fk_severity_overrides_approved_by_id", type_="foreignkey")
        batch_op.drop_column("approved_by_id")
    op.drop_column("severity_overrides", "review_note")
    op.drop_column("severity_overrides", "approved_at")
    op.drop_column("severity_overrides", "status")

    with op.batch_alter_table("finding_templates") as batch_op:
        batch_op.drop_constraint("fk_finding_templates_created_by_id", type_="foreignkey")
        batch_op.drop_column("created_by_id")
    op.drop_column("finding_templates", "created_at")
    op.drop_column("finding_templates", "is_latest")
    op.drop_column("finding_templates", "family_id")
    op.drop_column("finding_templates", "version")
    op.drop_column("finding_templates", "category")
    op.drop_column("finding_templates", "standard_ref")
    op.drop_column("finding_templates", "standard")

    op.drop_column("findings", "risk_accepted_until")
    op.drop_column("findings", "status_reason")
    op.drop_column("findings", "cvss_custom_note")
    op.drop_column("findings", "cvss_custom_score")
