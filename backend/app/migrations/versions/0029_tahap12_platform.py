"""Tahap 12: multi-tenancy (org + tenant_id), feature flags, backup metadata."""
import sqlalchemy as sa
from alembic import op

revision = "0029"
down_revision = "0028"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tenants",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("slug", sa.String(64), nullable=False, unique=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.add_column("engagements", sa.Column("tenant_id", sa.Integer, nullable=True))
    with op.batch_alter_table("engagements") as batch_op:
        batch_op.create_foreign_key("fk_engagements_tenant_id", "tenants",
                                    ["tenant_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_engagements_tenant_id", "engagements", ["tenant_id"])

    op.create_table(
        "feature_flags",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("key", sa.String(64), nullable=False, unique=True),
        sa.Column("enabled", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("description", sa.String(500), nullable=False, server_default=""),
        sa.Column("updated_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )

    op.create_table(
        "backup_records",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("kind", sa.String(24), nullable=False, server_default="snapshot"),
        sa.Column("path", sa.String(500), nullable=False),
        sa.Column("checksum_sha256", sa.String(64), nullable=False),
        sa.Column("size_bytes", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("backup_records")
    op.drop_table("feature_flags")
    op.drop_index("ix_engagements_tenant_id", table_name="engagements")
    with op.batch_alter_table("engagements") as batch_op:
        batch_op.drop_constraint("fk_engagements_tenant_id", type_="foreignkey")
    op.drop_column("engagements", "tenant_id")
    op.drop_table("tenants")
