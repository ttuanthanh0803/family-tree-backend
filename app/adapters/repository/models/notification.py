from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.adapters.repository.models.base import BaseModel


class Notification(BaseModel):
    __tablename__ = "notifications"

    __table_args__ = (
        Index("ix_notifications_recipient", "recipient_id", "is_read"),
        Index("ix_notifications_clan", "clan_id"),
    )

    clan_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("clans.id", ondelete="CASCADE"), default=None
    )
    sender_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    recipient_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    title: Mapped[str] = mapped_column(String, nullable=False)
    message: Mapped[str | None] = mapped_column(Text, default=None)
    notification_type: Mapped[str] = mapped_column(String, nullable=False)

    reference_type: Mapped[str | None] = mapped_column(String, default=None)
    reference_id: Mapped[UUID | None] = mapped_column(default=None)

    is_read: Mapped[bool] = mapped_column(
        nullable=False, server_default="false", default=False
    )
    read_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )
