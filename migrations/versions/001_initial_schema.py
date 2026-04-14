"""initial_schema

Revision ID: 001
Revises: None
Create Date: 2026-04-14

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # --- users ---
    op.create_table(
        "users",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("phone_number", sa.String(), nullable=False),
        sa.Column("hashed_password", sa.String(), nullable=False),
        sa.Column("full_name", sa.String(), nullable=True),
        sa.Column("avatar_url", sa.String(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("must_change_password", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("system_role", sa.String(), nullable=False, server_default=sa.text("'user'")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_phone_number", "users", ["phone_number"], unique=True)
    op.create_check_constraint(
        "ck_users_system_role",
        "users",
        "system_role IN ('admin', 'user')",
    )
    op.create_index(
        "uq_users_single_system_admin",
        "users",
        ["system_role"],
        unique=True,
        postgresql_where=sa.text("system_role = 'admin'"),
        sqlite_where=sa.text("system_role = 'admin'"),
    )

    # --- clans ---
    op.create_table(
        "clans",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("avatar_url", sa.String(), nullable=True),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # --- clan_members ---
    op.create_table(
        "clan_members",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("clan_id", UUID(as_uuid=True), sa.ForeignKey("clans.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(), nullable=False, server_default=sa.text("'member'")),
        sa.Column("linked_person_id", UUID(as_uuid=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("joined_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_unique_constraint("uq_clan_user", "clan_members", ["clan_id", "user_id"])
    op.create_unique_constraint("uq_clan_person_link", "clan_members", ["linked_person_id"])
    op.create_check_constraint(
        "ck_clan_members_role",
        "clan_members",
        "role IN ('owner', 'editor', 'member')",
    )
    op.create_index("ix_clan_members_clan_id", "clan_members", ["clan_id"])
    op.create_index("ix_clan_members_user_id", "clan_members", ["user_id"])
    op.create_index(
        "uq_clan_single_active_owner",
        "clan_members",
        ["clan_id"],
        unique=True,
        postgresql_where=sa.text("role = 'owner' AND is_active"),
        sqlite_where=sa.text("role = 'owner' AND is_active = 1"),
    )

    # --- notifications ---
    op.create_table(
        "notifications",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("clan_id", UUID(as_uuid=True), sa.ForeignKey("clans.id", ondelete="CASCADE"), nullable=True),
        sa.Column("sender_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("recipient_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("notification_type", sa.String(), nullable=False),
        sa.Column("reference_type", sa.String(), nullable=True),
        sa.Column("reference_id", UUID(as_uuid=True), nullable=True),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_notifications_recipient", "notifications", ["recipient_id", "is_read"])
    op.create_index("ix_notifications_clan", "notifications", ["clan_id"])


def downgrade() -> None:
    op.drop_table("notifications")
    op.drop_table("clan_members")
    op.drop_table("clans")
    op.drop_table("users")
