from uuid import UUID

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.repository.models.notification import Notification
from tests.helpers import get_current_user, register_and_get_token


@pytest.mark.asyncio
async def test_user_can_mark_own_notification_read(
    client: AsyncClient, db: AsyncSession
):
    token, _ = await register_and_get_token(client, "0123000000")
    current_user = await get_current_user(client, token)

    notification = Notification(
        recipient_id=UUID(current_user["id"]),
        title="Hello",
        notification_type="system",
    )
    db.add(notification)
    await db.commit()
    await db.refresh(notification)

    response = await client.post(
        f"/api/notifications/{notification.id}/read",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    await db.refresh(notification)
    assert notification.is_read is True


@pytest.mark.asyncio
async def test_user_cannot_mark_other_users_notification_read(
    client: AsyncClient, db: AsyncSession
):
    owner_token, _ = await register_and_get_token(client, "0123000001")
    owner_user = await get_current_user(client, owner_token)
    other_token, _ = await register_and_get_token(client, "0123000002")

    notification = Notification(
        recipient_id=UUID(owner_user["id"]),
        title="Private",
        notification_type="system",
    )
    db.add(notification)
    await db.commit()
    await db.refresh(notification)

    response = await client.post(
        f"/api/notifications/{notification.id}/read",
        headers={"Authorization": f"Bearer {other_token}"},
    )

    assert response.status_code == 404
    await db.refresh(notification)
    assert notification.is_read is False
