from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.adapters.repository.models.base import BaseModel


class ClanMember(BaseModel):
    __tablename__ = "clan_members"

    __table_args__ = (
        UniqueConstraint("clan_id", "user_id", name="uq_clan_user"),
        UniqueConstraint("linked_member_id", name="uq_clan_member_link"),
        Index(
            "uq_clan_single_active_owner",
            "clan_id",
            unique=True,
            postgresql_where=text("role = 'owner' AND is_active"),
            sqlite_where=text("role = 'owner' AND is_active = 1"),
        ),
        CheckConstraint(
            "role IN ('owner', 'admin', 'editor', 'viewer')",
            name="ck_clan_members_role",
        ),
    )

    clan_id: Mapped[UUID] = mapped_column(
        ForeignKey("clans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(
        String, nullable=False, server_default="'viewer'", default="viewer"
    )
    linked_member_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("members.id", ondelete="SET NULL"), default=None
    )
    is_active: Mapped[bool] = mapped_column(
        nullable=False, server_default="true", default=True
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    clan = relationship("Clan", lazy="selectin")
    user = relationship("User", lazy="selectin")
    linked_member = relationship("Member", lazy="selectin")
