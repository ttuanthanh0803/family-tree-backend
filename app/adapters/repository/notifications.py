from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.repository.mappers import create_fields, to_notification_record
from app.adapters.repository.models.notification import Notification
from app.core.models.notifications import CreateNotification, NotificationRecord
from app.core.ports.notifications import NotificationRepositoryPort


class SqlAlchemyNotificationRepository(NotificationRepositoryPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def list_for_user(
        self,
        user_id: UUID,
        *,
        unread_only: bool = False,
        skip: int = 0,
        limit: int = 50,
    ) -> list[NotificationRecord]:
        stmt = (
            select(Notification)
            .where(Notification.recipient_id == user_id)
            .order_by(Notification.created_at.desc())
        )
        if unread_only:
            stmt = stmt.where(Notification.is_read == False)  # noqa: E712
        result = await self._session.execute(stmt.offset(skip).limit(limit))
        return [to_notification_record(item) for item in result.scalars().all()]

    async def create(self, notification: CreateNotification) -> NotificationRecord:
        db_obj = Notification(**create_fields(notification))
        self._session.add(db_obj)
        await self._session.flush()
        await self._session.refresh(db_obj)
        return to_notification_record(db_obj)

    async def mark_read(self, notification_id: UUID, user_id: UUID) -> bool:
        result = await self._session.execute(
            update(Notification)
            .where(
                Notification.id == notification_id,
                Notification.recipient_id == user_id,
            )
            .values(is_read=True, read_at=datetime.now(timezone.utc))
        )
        await self._session.flush()
        return result.rowcount > 0  # type: ignore[union-attr]

    async def mark_all_read(self, user_id: UUID) -> int:
        result = await self._session.execute(
            update(Notification)
            .where(
                Notification.recipient_id == user_id,
                Notification.is_read == False,  # noqa: E712
            )
            .values(is_read=True, read_at=datetime.now(timezone.utc))
        )
        await self._session.flush()
        return result.rowcount  # type: ignore[return-value]
