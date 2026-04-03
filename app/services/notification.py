from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import NotificationNotFoundException
from app.models.notification import Notification
from app.repositories.notification import notification_repo


async def get_user_notifications(
    db: AsyncSession,
    user_id: UUID,
    *,
    unread_only: bool = False,
    skip: int = 0,
    limit: int = 50,
) -> list[Notification]:
    return await notification_repo.get_for_user(
        db, user_id, unread_only=unread_only, skip=skip, limit=limit
    )


async def create_notification(
    db: AsyncSession,
    *,
    recipient_id: UUID,
    title: str,
    message: str | None = None,
    notification_type: str = "system",
    clan_id: UUID | None = None,
    sender_id: UUID | None = None,
    reference_type: str | None = None,
    reference_id: UUID | None = None,
) -> Notification:
    notif = Notification(
        clan_id=clan_id,
        sender_id=sender_id,
        recipient_id=recipient_id,
        title=title,
        message=message,
        notification_type=notification_type,
        reference_type=reference_type,
        reference_id=reference_id,
    )
    db.add(notif)
    await db.flush()
    await db.refresh(notif)
    await db.commit()
    return notif


async def mark_read(db: AsyncSession, notification_id: UUID, user_id: UUID) -> bool:
    result = await notification_repo.mark_read(db, notification_id, user_id)
    if not result:
        raise NotificationNotFoundException()
    await db.commit()
    return result


async def mark_all_read(db: AsyncSession, user_id: UUID) -> int:
    count = await notification_repo.mark_all_read(db, user_id)
    await db.commit()
    return count
