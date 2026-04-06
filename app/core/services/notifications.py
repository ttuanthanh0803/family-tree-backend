from uuid import UUID

from app.core.errors import NotFoundError
from app.core.models.notifications import CreateNotification, NotificationRecord
from app.core.ports.unit_of_work import UnitOfWorkPort


async def list_notifications(
    uow: UnitOfWorkPort,
    user_id: UUID,
    *,
    unread_only: bool = False,
    skip: int = 0,
    limit: int = 50,
) -> list[NotificationRecord]:
    return await uow.notifications.list_for_user(
        user_id,
        unread_only=unread_only,
        skip=skip,
        limit=limit,
    )


async def create_notification(
    uow: UnitOfWorkPort, data: CreateNotification
) -> NotificationRecord:
    notification = await uow.notifications.create(data)
    await uow.commit()
    return notification


async def mark_notification_read(
    uow: UnitOfWorkPort, notification_id: UUID, user_id: UUID
) -> None:
    marked = await uow.notifications.mark_read(notification_id, user_id)
    if not marked:
        raise NotFoundError("Notification not found")
    await uow.commit()


async def mark_all_notifications_read(uow: UnitOfWorkPort, user_id: UUID) -> int:
    count = await uow.notifications.mark_all_read(user_id)
    await uow.commit()
    return count
