"""Fase 0 & 1: Kickoff Checklist, MoM, Action Item, Decision Log, Review Round, Report Section, Channel, Chat Message.
Extends tickets with linked_mom_id.

Revision ID: 0009
Revises: 0008
"""
import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "kickoff_items",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("item", sa.String(300), nullable=False),
        sa.Column("owner_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("due_date", sa.Date, nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("evidence_file", sa.String(255), nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_kickoff_items_engagement_id", "kickoff_items", ["engagement_id"])
    op.create_index("ix_kickoff_items_status", "kickoff_items", ["status"])

    op.create_table(
        "moms",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("date", sa.Date, nullable=False),
        sa.Column("attendees", sa.Text, nullable=False),
        sa.Column("agenda", sa.Text, nullable=False),
        sa.Column("decisions", sa.Text, nullable=False),
        sa.Column("action_items", sa.Text, nullable=False),
        sa.Column("attachments", sa.Text, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
        sa.Column("published_at", sa.DateTime, nullable=True),
    )
    op.create_index("ix_moms_engagement_id", "moms", ["engagement_id"])
    op.create_index("ix_moms_status", "moms", ["status"])

    op.create_table(
        "action_items",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("mom_id", sa.Integer, sa.ForeignKey("moms.id", ondelete="CASCADE"), nullable=True),
        sa.Column("ticket_id", sa.Integer, sa.ForeignKey("tickets.id", ondelete="SET NULL"), nullable=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("assignee_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("due", sa.Date, nullable=True),
        sa.Column("priority", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_action_items_mom_id", "action_items", ["mom_id"])
    op.create_index("ix_action_items_ticket_id", "action_items", ["ticket_id"])
    op.create_index("ix_action_items_engagement_id", "action_items", ["engagement_id"])
    op.create_index("ix_action_items_status", "action_items", ["status"])

    op.create_table(
        "decision_logs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("decision", sa.Text, nullable=False),
        sa.Column("rationale", sa.Text, nullable=False),
        sa.Column("impact", sa.Text, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("supersedes_id", sa.Integer, sa.ForeignKey("decision_logs.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_decision_logs_engagement_id", "decision_logs", ["engagement_id"])
    op.create_index("ix_decision_logs_status", "decision_logs", ["status"])
    op.create_index("ix_decision_logs_supersedes_id", "decision_logs", ["supersedes_id"])

    op.create_table(
        "review_rounds",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("entity_type", sa.String(24), nullable=False),
        sa.Column("entity_id", sa.Integer, nullable=False),
        sa.Column("round_no", sa.Integer, nullable=False),
        sa.Column("decision", sa.String(16), nullable=False),
        sa.Column("reason_category", sa.String(24), nullable=False),
        sa.Column("feedback", sa.Text, nullable=False),
        sa.Column("suggested_diff", sa.Text, nullable=False),
        sa.Column("signed_hash", sa.String(64), nullable=False),
        sa.Column("signed_at", sa.DateTime, nullable=True),
        sa.Column("reviewer_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_review_rounds_entity_type", "review_rounds", ["entity_type"])
    op.create_index("ix_review_rounds_entity_id", "review_rounds", ["entity_id"])

    op.create_table(
        "report_sections",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("report_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("section", sa.String(64), nullable=False),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("watermark", sa.String(64), nullable=False),
        sa.Column("approved", sa.Boolean, nullable=False),
        sa.Column("published_at", sa.DateTime, nullable=True),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("updated_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_report_sections_report_id", "report_sections", ["report_id"])
    op.create_index("ix_report_sections_status", "report_sections", ["status"])

    op.create_table(
        "channels",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("type", sa.String(16), nullable=False),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_channels_engagement_id", "channels", ["engagement_id"])

    op.create_table(
        "chat_messages",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("channel_id", sa.Integer, sa.ForeignKey("channels.id", ondelete="CASCADE"), nullable=False),
        sa.Column("author_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("entity_type", sa.String(24), nullable=False),
        sa.Column("entity_id", sa.Integer, nullable=True),
        sa.Column("read_receipt", sa.Text, nullable=False),
        sa.Column("edited_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_chat_channel_created", "chat_messages", ["channel_id", "created_at"])
    op.create_index("ix_chat_messages_channel_id", "chat_messages", ["channel_id"])
    op.create_index("ix_chat_messages_created_at", "chat_messages", ["created_at"])

    with op.batch_alter_table("tickets") as batch_op:
        batch_op.add_column(sa.Column("linked_mom_id", sa.Integer, nullable=True))
        batch_op.create_foreign_key(
            "fk_tickets_linked_mom_id", "moms", ["linked_mom_id"], ["id"], ondelete="SET NULL"
        )
        batch_op.create_index("ix_tickets_linked_mom_id", ["linked_mom_id"])


def downgrade() -> None:
    with op.batch_alter_table("tickets") as batch_op:
        batch_op.drop_constraint("fk_tickets_linked_mom_id", type_="foreignkey")
        batch_op.drop_index("ix_tickets_linked_mom_id")
        batch_op.drop_column("linked_mom_id")
    op.drop_table("chat_messages")
    op.drop_table("channels")
    op.drop_table("report_sections")
    op.drop_table("review_rounds")
    op.drop_table("decision_logs")
    op.drop_table("action_items")
    op.drop_table("moms")
    op.drop_table("kickoff_items")
