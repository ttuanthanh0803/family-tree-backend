from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class NotificationRecord:
    id: UUID
    clan_id: UUID | None
    sender_id: UUID | None
    recipient_id: UUID
    title: str
    message: str | None
    notification_type: str
    reference_type: str | None
    reference_id: UUID | None
    is_read: bool
    read_at: datetime | None
    created_at: datetime


@dataclass(slots=True)
class CreateNotification:
    recipient_id: UUID
    title: str
    message: str | None = None
    notification_type: str = "system"
    clan_id: UUID | None = None
    sender_id: UUID | None = None
    reference_type: str | None = None
    reference_id: UUID | None = None
