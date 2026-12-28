"""Tambah indeks pada kolom filter utama: findings (severity, status, review_status)
dan engagements (status) untuk percepat query dasbor, filter, dan pengurutan.

Revision ID: 0007
Revises: 0006
"""
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

def upgrade() -> None:
    with op.batch_alter_table("findings") as batch:
        batch.create_index("ix_findings_severity", ["severity"])
        batch.create_index("ix_findings_status", ["status"])
        batch.create_index("ix_findings_review_status", ["review_status"])
    with op.batch_alter_table("engagements") as batch:
        batch.create_index("ix_engagements_status", ["status"])


def downgrade() -> None:
    with op.batch_alter_table("engagements") as batch:
        batch.drop_index("ix_engagements_status")
    with op.batch_alter_table("findings") as batch:
        batch.drop_index("ix_findings_review_status")
        batch.drop_index("ix_findings_status")
        batch.drop_index("ix_findings_severity")
