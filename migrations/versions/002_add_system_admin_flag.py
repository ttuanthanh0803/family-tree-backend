"""add_system_admin_flag

Revision ID: 002
Revises: 001
Create Date: 2026-04-03

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "002"
down_revision: str | None = "001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "is_system_admin",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.create_index(
        "uq_users_single_system_admin",
        "users",
        ["is_system_admin"],
        unique=True,
        postgresql_where=sa.text("is_system_admin"),
        sqlite_where=sa.text("is_system_admin = 1"),
    )


def downgrade() -> None:
    op.drop_index("uq_users_single_system_admin", table_name="users")
    op.drop_column("users", "is_system_admin")
