"""Widen storage for encrypted TOTP MFA secrets.

Revision ID: 0006
Revises: 0005
"""
import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.alter_column(
            "totp_secret",
            existing_type=sa.String(length=64),
            type_=sa.String(length=255),
            existing_nullable=True,
        )


def downgrade() -> None:
    # Encrypted Fernet values exceed 64 characters. Refuse a destructive
    # downgrade rather than silently truncating active MFA credentials.
    raise RuntimeError("Cannot downgrade: encrypted TOTP secrets require 255 characters.")
