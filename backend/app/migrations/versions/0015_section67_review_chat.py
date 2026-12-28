"""Section 6 & 7 — Comment & Review Collaboration, ChatGroup & Real-time Communication.

Revision ID: 0015
Revises: 0014
"""
import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()

    op.create_table(
        "review_queues",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("entity_type", sa.String(24), nullable=False),
        sa.Column("entity_id", sa.Integer, nullable=False),
        sa.Column("reviewer_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("priority", sa.String(16), nullable=False),
        sa.Column("age_days", sa.Integer, nullable=False),
        sa.Column("review_round", sa.Integer, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_review_queues_engagement_id", "review_queues", ["engagement_id"])
    op.create_index("ix_review_queues_entity", "review_queues", ["entity_type", "entity_id"])
    op.create_index("ix_review_queues_entity_id", "review_queues", ["entity_id"])
    op.create_index("ix_review_queues_status", "review_queues", ["status"])

    op.create_table(
        "review_suggestions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("entity_type", sa.String(24), nullable=False),
        sa.Column("entity_id", sa.Integer, nullable=False),
        sa.Column("field_name", sa.String(64), nullable=False),
        sa.Column("original_text", sa.Text, nullable=False),
        sa.Column("suggested_text", sa.Text, nullable=False),
        sa.Column("diff_hunks", sa.Text, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("suggested_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("reviewed_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("reviewed_at", sa.DateTime, nullable=True),
        sa.Column("review_note", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_review_suggestions_engagement_id", "review_suggestions", ["engagement_id"])
    op.create_index("ix_review_suggestions_entity", "review_suggestions", ["entity_type", "entity_id"])
    op.create_index("ix_review_suggestions_entity_id", "review_suggestions", ["entity_id"])
    op.create_index("ix_review_suggestions_status", "review_suggestions", ["status"])

    op.create_table(
        "review_checklists",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("entity_type", sa.String(24), nullable=False),
        sa.Column("entity_id", sa.Integer, nullable=False),
        sa.Column("checklist_type", sa.String(64), nullable=False),
        sa.Column("item_name", sa.String(200), nullable=False),
        sa.Column("is_required", sa.Boolean, nullable=False),
        sa.Column("is_passed", sa.Boolean, nullable=False),
        sa.Column("notes", sa.Text, nullable=False),
        sa.Column("checked_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("checked_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_review_checklists_engagement_id", "review_checklists", ["engagement_id"])
    op.create_index("ix_review_checklists_entity", "review_checklists", ["entity_type", "entity_id"])
    op.create_index("ix_review_checklists_entity_id", "review_checklists", ["entity_id"])

    op.create_table(
        "direct_messages",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("conversation_id", sa.String(100), nullable=False),
        sa.Column("sender_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("recipient_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("read_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_direct_messages_conversation", "direct_messages", ["conversation_id", "created_at"])
    op.create_index("ix_direct_messages_conversation_id", "direct_messages", ["conversation_id"])
    op.create_index("ix_direct_messages_created_at", "direct_messages", ["created_at"])
    op.create_index("ix_direct_messages_sender_id", "direct_messages", ["sender_id"])
    op.create_index("ix_direct_messages_recipient_id", "direct_messages", ["recipient_id"])

    op.create_table(
        "auto_bot_notifications",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("channel", sa.String(64), nullable=False),
        sa.Column("event_type", sa.String(32), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("entity_type", sa.String(24), nullable=False),
        sa.Column("entity_id", sa.Integer, nullable=True),
        sa.Column("delivered", sa.Boolean, nullable=False),
        sa.Column("delivered_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_auto_bot_notifications_engagement_id", "auto_bot_notifications", ["engagement_id"])
    op.create_index("ix_auto_bot_notifications_channel", "auto_bot_notifications", ["channel", "created_at"])
    op.create_index("ix_auto_bot_notifications_created_at", "auto_bot_notifications", ["created_at"])


def downgrade() -> None:
    bind = op.get_bind()

    op.drop_index("ix_auto_bot_notifications_created_at")
    op.drop_index("ix_auto_bot_notifications_channel")
    op.drop_index("ix_auto_bot_notifications_engagement_id")
    op.drop_table("auto_bot_notifications")

    op.drop_index("ix_direct_messages_recipient_id")
    op.drop_index("ix_direct_messages_sender_id")
    op.drop_index("ix_direct_messages_created_at")
    op.drop_index("ix_direct_messages_conversation_id")
    op.drop_index("ix_direct_messages_conversation")
    op.drop_table("direct_messages")

    op.drop_index("ix_review_checklists_entity_id")
    op.drop_index("ix_review_checklists_entity")
    op.drop_index("ix_review_checklists_engagement_id")
    op.drop_table("review_checklists")

    op.drop_index("ix_review_suggestions_status")
    op.drop_index("ix_review_suggestions_entity_id")
    op.drop_index("ix_review_suggestions_entity")
    op.drop_index("ix_review_suggestions_engagement_id")
    op.drop_table("review_suggestions")

    op.drop_index("ix_review_queues_status")
    op.drop_index("ix_review_queues_entity_id")
    op.drop_index("ix_review_queues_entity")
    op.drop_index("ix_review_queues_engagement_id")
    op.drop_table("review_queues")
