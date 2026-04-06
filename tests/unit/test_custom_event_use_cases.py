from uuid import uuid4

import pytest

from app.core.errors import NotFoundError
from app.core.models.custom_events import CreateCustomEvent, UpdateCustomEvent
from app.core.models.genealogy import CreateMember
from app.core.services.custom_events import (
    create_custom_event,
    update_custom_event,
)
from tests.unit.fakes import FakeUnitOfWork


@pytest.mark.asyncio
async def test_create_custom_event_rejects_member_from_other_clan():
    uow = FakeUnitOfWork()
    clan_id = uuid4()
    foreign_clan_id = uuid4()
    foreign_member = await uow.members.create(
        foreign_clan_id,
        CreateMember(full_name="Foreign Member", gender="male"),
    )

    with pytest.raises(NotFoundError):
        await create_custom_event(
            uow,
            clan_id=clan_id,
            created_by=uuid4(),
            data=CreateCustomEvent(
                title="Clan Event",
                member_ids=[foreign_member.id],
            ),
        )


@pytest.mark.asyncio
async def test_update_custom_event_updates_member_ids_and_commits():
    uow = FakeUnitOfWork()
    clan_id = uuid4()
    member = await uow.members.create(
        clan_id,
        CreateMember(full_name="Clan Member", gender="female"),
    )
    event = await uow.custom_events.create(
        clan_id,
        uuid4(),
        CreateCustomEvent(title="Original"),
    )

    updated = await update_custom_event(
        uow,
        event_id=event.id,
        clan_id=clan_id,
        data=UpdateCustomEvent(
            member_ids=[member.id],
            fields_set={"member_ids"},
        ),
    )

    assert updated.member_ids == [member.id]
    assert uow.commit_count == 1
