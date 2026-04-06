from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.adapters.repository.models.base import BaseModel


class Member(BaseModel):
    __tablename__ = "members"

    __table_args__ = (
        CheckConstraint(
            "gender IN ('male', 'female', 'other')", name="ck_members_gender"
        ),
        UniqueConstraint("clan_id", "phone_number", name="uq_member_clan_phone"),
        Index("ix_members_clan_id", "clan_id"),
        Index("ix_members_birth_md", "birth_month", "birth_day"),
        Index("ix_members_death_md", "death_month", "death_day"),
    )

    clan_id: Mapped[UUID] = mapped_column(
        ForeignKey("clans.id", ondelete="CASCADE"), nullable=False
    )
    full_name: Mapped[str] = mapped_column(String, nullable=False)
    gender: Mapped[str] = mapped_column(String, nullable=False)

    birth_year: Mapped[int | None] = mapped_column(default=None)
    birth_month: Mapped[int | None] = mapped_column(default=None)
    birth_day: Mapped[int | None] = mapped_column(default=None)

    death_year: Mapped[int | None] = mapped_column(default=None)
    death_month: Mapped[int | None] = mapped_column(default=None)
    death_day: Mapped[int | None] = mapped_column(default=None)

    death_month_lunar: Mapped[int | None] = mapped_column(default=None)
    death_day_lunar: Mapped[int | None] = mapped_column(default=None)

    is_deceased: Mapped[bool] = mapped_column(
        nullable=False, server_default="false", default=False
    )
    is_in_law: Mapped[bool] = mapped_column(
        nullable=False, server_default="false", default=False
    )

    birth_order: Mapped[int | None] = mapped_column(default=None)
    generation: Mapped[int | None] = mapped_column(default=None)
    other_names: Mapped[str | None] = mapped_column(String, default=None)

    avatar_url: Mapped[str | None] = mapped_column(String, default=None)
    note: Mapped[str | None] = mapped_column(Text, default=None)
    phone_number: Mapped[str | None] = mapped_column(String, default=None)
    occupation: Mapped[str | None] = mapped_column(String, default=None)
    current_residence: Mapped[str | None] = mapped_column(String, default=None)
