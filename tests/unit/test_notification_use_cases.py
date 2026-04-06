from uuid import uuid4

import pytest

from app.core.errors import NotFoundError
from app.core.models.notifications import CreateNotification
from app.core.services.notifications import (
    create_notification,
    mark_all_notifications_read,
    mark_notification_read,
)
from tests.unit.fakes import FakeUnitOfWork


@pytest.mark.asyncio
async def test_mark_notification_read_raises_for_missing_notification():
    uow = FakeUnitOfWork()

    with pytest.raises(NotFoundError):
        await mark_notification_read(uow, uuid4(), uuid4())


@pytest.mark.asyncio
async def test_mark_all_notifications_read_commits_changes():
    uow = FakeUnitOfWork()
    user_id = uuid4()

    await create_notification(
        uow,
        CreateNotification(recipient_id=user_id, title="One"),
    )
    await create_notification(
        uow,
        CreateNotification(recipient_id=user_id, title="Two"),
    )
    previous_commit_count = uow.commit_count

    count = await mark_all_notifications_read(uow, user_id)

    assert count == 2
    assert uow.commit_count == previous_commit_count + 1
