from uuid import UUID

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.adapters.repository.models.base import BaseModel


class Event(BaseModel):
    __tablename__ = "events"

    __table_args__ = (Index("ix_events_clan_id", "clan_id"),)

    clan_id: Mapped[UUID] = mapped_column(
        ForeignKey("clans.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, default=None)
    event_type: Mapped[str] = mapped_column(String, nullable=False)

    event_year: Mapped[int | None] = mapped_column(default=None)
    event_month: Mapped[int | None] = mapped_column(default=None)
    event_day: Mapped[int | None] = mapped_column(default=None)

    is_recurring: Mapped[bool] = mapped_column(
        nullable=False, server_default="false", default=False
    )

    created_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )

    members = relationship("Member", secondary="event_members", lazy="selectin")
