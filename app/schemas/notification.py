from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class NotificationCreate(BaseModel):
    clan_id: UUID | None = None
    recipient_id: UUID
    title: str
    message: str | None = None
    notification_type: str = "system"
    reference_type: str | None = None
    reference_id: UUID | None = None


class NotificationResponse(BaseModel):
    id: UUID
    clan_id: UUID | None = None
    sender_id: UUID | None = None
    recipient_id: UUID
    title: str
    message: str | None = None
    notification_type: str
    reference_type: str | None = None
    reference_id: UUID | None = None
    is_read: bool
    read_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
