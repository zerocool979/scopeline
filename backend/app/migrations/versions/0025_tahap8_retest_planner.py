"""Tahap 8: retest planner (planned_at, checklist), matrix verdict/reason/evidence."""
import sqlalchemy as sa
from alembic import op

revision = "0025"
down_revision = "0024"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("retests", sa.Column("planned_at", sa.Date, nullable=True))
    op.add_column("retests", sa.Column("checklist", sa.Text, nullable=False, server_default=""))

    op.add_column("fix_verification_matrix", sa.Column("verdict", sa.String(16), nullable=True))
    op.add_column("fix_verification_matrix", sa.Column("reason", sa.Text, nullable=False, server_default=""))
    op.add_column("fix_verification_matrix", sa.Column("evidence_id", sa.Integer, nullable=True))
    with op.batch_alter_table("fix_verification_matrix") as batch_op:
        batch_op.create_foreign_key(
            "fk_fix_verification_matrix_evidence_id", "evidence",
            ["evidence_id"], ["id"], ondelete="SET NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table("fix_verification_matrix") as batch_op:
        batch_op.drop_constraint("fk_fix_verification_matrix_evidence_id", type_="foreignkey")
    op.drop_column("fix_verification_matrix", "evidence_id")
    op.drop_column("fix_verification_matrix", "reason")
    op.drop_column("fix_verification_matrix", "verdict")

    op.drop_column("retests", "checklist")
    op.drop_column("retests", "planned_at")
