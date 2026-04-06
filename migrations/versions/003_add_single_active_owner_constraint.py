"""add_single_active_owner_constraint

Revision ID: 003
Revises: 002
Create Date: 2026-04-04

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "003"
down_revision: str | None = "002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "uq_clan_single_active_owner",
        "clan_members",
        ["clan_id"],
        unique=True,
        postgresql_where=sa.text("role = 'owner' AND is_active"),
        sqlite_where=sa.text("role = 'owner' AND is_active = 1"),
    )


def downgrade() -> None:
    op.drop_index("uq_clan_single_active_owner", table_name="clan_members")
