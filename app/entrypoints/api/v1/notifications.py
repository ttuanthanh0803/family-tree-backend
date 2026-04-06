from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.core.services import notifications as notification_app
from app.entrypoints.api.dependencies import CurrentUserDep, UnitOfWorkDep
from app.entrypoints.api.mappers import to_notification_response
from app.entrypoints.api.schemas.notification import NotificationResponse
from app.entrypoints.api.v1.params import DEFAULT_NOTIFICATION_LIMIT, MAX_PAGE_LIMIT

router = APIRouter(tags=["Notifications"])

NotificationSkip = Annotated[int, Query(ge=0)]
NotificationLimit = Annotated[int, Query(ge=1, le=MAX_PAGE_LIMIT)]


@router.get("", response_model=list[NotificationResponse])
async def list_notifications(
    uow: UnitOfWorkDep,
    current_user: CurrentUserDep,
    skip: NotificationSkip = 0,
    limit: NotificationLimit = DEFAULT_NOTIFICATION_LIMIT,
    unread_only: bool = False,
) -> list[NotificationResponse]:
    notifications = await notification_app.list_notifications(
        uow,
        current_user.id,
        unread_only=unread_only,
        skip=skip,
        limit=limit,
    )
    return [to_notification_response(item) for item in notifications]


@router.post("/{notification_id}/read")
async def mark_notification_read(
    notification_id: UUID,
    uow: UnitOfWorkDep,
    current_user: CurrentUserDep,
) -> dict:
    await notification_app.mark_notification_read(uow, notification_id, current_user.id)
    return {"message": "Marked as read"}


@router.post("/read-all")
async def mark_all_read(
    uow: UnitOfWorkDep,
    current_user: CurrentUserDep,
) -> dict:
    count = await notification_app.mark_all_notifications_read(uow, current_user.id)
    return {"message": f"Marked {count} notifications as read"}
