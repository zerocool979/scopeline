"""Section 4 — Ticketing & Issue Workflow: TicketWorkflow, SLAPolicy, TicketSLA, TicketTemplate, Worklog.

Revision ID: 0013
Revises: 0012
"""
import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()

    op.create_table(
        "ticket_workflows",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("from_status", sa.String(16), nullable=False),
        sa.Column("to_status", sa.String(16), nullable=False),
        sa.Column("allowed_roles", sa.String(100), nullable=False),
        sa.Column("required_fields", sa.String(200), nullable=False),
        sa.Column("condition_reason_required", sa.Boolean, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
        sa.UniqueConstraint("engagement_id", "from_status", "to_status", name="uq_ticket_workflow_transition"),
    )
    op.create_index("ix_ticket_workflows_engagement_id", "ticket_workflows", ["engagement_id"])
    op.create_index("ix_ticket_workflows_status", "ticket_workflows", ["status"])

    op.create_table(
        "sla_policies",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ticket_type", sa.String(24), nullable=False),
        sa.Column("priority", sa.String(16), nullable=False),
        sa.Column("response_hours", sa.Integer, nullable=False),
        sa.Column("resolve_hours", sa.Integer, nullable=False),
        sa.Column("breach_action", sa.String(16), nullable=False),
        sa.Column("escalate_to_role", sa.String(16), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
        sa.UniqueConstraint("engagement_id", "ticket_type", "priority", name="uq_sla_policy"),
    )
    op.create_index("ix_sla_policies_engagement_id", "sla_policies", ["engagement_id"])

    op.create_table(
        "ticket_slas",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("ticket_id", sa.Integer, sa.ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("response_due_at", sa.DateTime, nullable=True),
        sa.Column("resolve_due_at", sa.DateTime, nullable=True),
        sa.Column("first_responded_at", sa.DateTime, nullable=True),
        sa.Column("resolved_at", sa.DateTime, nullable=True),
        sa.Column("response_breached", sa.Boolean, nullable=False),
        sa.Column("resolve_breached", sa.Boolean, nullable=False),
        sa.Column("escalated_at", sa.DateTime, nullable=True),
        sa.Column("escalation_count", sa.Integer, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
        sa.UniqueConstraint("ticket_id", name="uq_ticket_sla"),
    )
    op.create_index("ix_ticket_slas_ticket_id", "ticket_slas", ["ticket_id"])

    op.create_table(
        "ticket_templates",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("type", sa.String(24), nullable=False),
        sa.Column("priority", sa.String(16), nullable=False),
        sa.Column("labels", sa.String(500), nullable=False),
        sa.Column("is_recurring", sa.Boolean, nullable=False),
        sa.Column("recurring_cron", sa.String(100), nullable=False),
        sa.Column("last_generated_at", sa.DateTime, nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_ticket_templates_engagement_id", "ticket_templates", ["engagement_id"])
    op.create_index("ix_ticket_templates_status", "ticket_templates", ["status"])

    op.create_table(
        "worklogs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("engagement_id", sa.Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("entity_type", sa.String(24), nullable=False),
        sa.Column("entity_id", sa.Integer, nullable=False),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("activity", sa.String(32), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("started_at", sa.DateTime, nullable=False),
        sa.Column("stopped_at", sa.DateTime, nullable=True),
        sa.Column("duration_minutes", sa.Integer, nullable=False),
        sa.Column("is_billable", sa.Boolean, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    op.create_index("ix_worklogs_engagement_id", "worklogs", ["engagement_id"])
    op.create_index("ix_worklogs_entity", "worklogs", ["entity_type", "entity_id"])
    op.create_index("ix_worklogs_entity_id", "worklogs", ["entity_id"])
    op.create_index("ix_worklogs_user_id", "worklogs", ["user_id"])


def downgrade() -> None:
    op.drop_table("worklogs")
    op.drop_table("ticket_templates")
    op.drop_table("ticket_slas")
    op.drop_table("sla_policies")
    op.drop_table("ticket_workflows")
