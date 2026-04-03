from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import Notification
from app.repositories.base import BaseRepository
from app.schemas.notification import NotificationCreate, NotificationResponse


class NotificationRepository(BaseRepository[Notification, NotificationCreate, NotificationResponse]):
    async def get_for_user(
        self,
        db: AsyncSession,
        user_id: UUID,
        *,
        unread_only: bool = False,
        skip: int = 0,
        limit: int = 50,
    ) -> list[Notification]:
        stmt = (
            select(Notification)
            .where(Notification.recipient_id == user_id)
            .order_by(Notification.created_at.desc())
        )
        if unread_only:
            stmt = stmt.where(Notification.is_read == False)  # noqa: E712
        result = await db.execute(stmt.offset(skip).limit(limit))
        return list(result.scalars().all())

    async def mark_read(
        self, db: AsyncSession, notification_id: UUID, user_id: UUID
    ) -> bool:
        from datetime import datetime, timezone

        result = await db.execute(
            update(Notification)
            .where(
                Notification.id == notification_id,
                Notification.recipient_id == user_id,
            )
            .values(is_read=True, read_at=datetime.now(timezone.utc))
        )
        await db.flush()
        return result.rowcount > 0  # type: ignore[union-attr]

    async def mark_all_read(self, db: AsyncSession, user_id: UUID) -> int:
        from datetime import datetime, timezone

        result = await db.execute(
            update(Notification)
            .where(
                Notification.recipient_id == user_id,
                Notification.is_read == False,  # noqa: E712
            )
            .values(is_read=True, read_at=datetime.now(timezone.utc))
        )
        await db.flush()
        return result.rowcount  # type: ignore[return-value]


notification_repo = NotificationRepository(Notification)
