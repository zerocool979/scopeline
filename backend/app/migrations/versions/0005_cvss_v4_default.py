"""Set CVSS v4.0 as the default version for newly stored assessments.

Revision ID: 0005
Revises: 0004

Existing v3.1 assessments are intentionally not relabeled or recalculated.
They remain historical records and must be reassessed with a CVSS v4.0 vector
before being treated as a current severity assessment.
"""
import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("findings") as batch:
        batch.alter_column(
            "cvss_version",
            existing_type=sa.String(length=8),
            existing_nullable=False,
            server_default="4.0",
        )
    with op.batch_alter_table("finding_templates") as batch:
        batch.alter_column(
            "cvss_version",
            existing_type=sa.String(length=8),
            existing_nullable=False,
            server_default="4.0",
        )


def downgrade() -> None:
    with op.batch_alter_table("finding_templates") as batch:
        batch.alter_column(
            "cvss_version",
            existing_type=sa.String(length=8),
            existing_nullable=False,
            server_default="3.1",
        )
    with op.batch_alter_table("findings") as batch:
        batch.alter_column(
            "cvss_version",
            existing_type=sa.String(length=8),
            existing_nullable=False,
            server_default="3.1",
        )
