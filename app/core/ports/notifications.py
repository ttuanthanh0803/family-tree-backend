from typing import Protocol
from uuid import UUID

from app.core.models.notifications import CreateNotification, NotificationRecord


class NotificationRepositoryPort(Protocol):
    async def list_for_user(
        self,
        user_id: UUID,
        *,
        unread_only: bool = False,
        skip: int = 0,
        limit: int = 50,
    ) -> list[NotificationRecord]:
        ...

    async def create(self, notification: CreateNotification) -> NotificationRecord:
        ...

    async def mark_read(self, notification_id: UUID, user_id: UUID) -> bool:
        ...

    async def mark_all_read(self, user_id: UUID) -> int:
        ...
