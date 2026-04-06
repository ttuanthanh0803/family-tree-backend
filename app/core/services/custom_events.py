from uuid import UUID

from app.core.errors import NotFoundError
from app.core.models.custom_events import (
    CreateCustomEvent,
    CustomEventRecord,
    UpdateCustomEvent,
)
from app.core.ports.unit_of_work import UnitOfWorkPort


async def _validate_event_member_ids(
    uow: UnitOfWorkPort, clan_id: UUID, member_ids: list[UUID]
) -> None:
    existing_member_ids = await uow.custom_events.get_existing_member_ids(
        clan_id, member_ids
    )
    missing_member_ids = [
        str(member_id)
        for member_id in dict.fromkeys(member_ids)
        if member_id not in existing_member_ids
    ]
    if missing_member_ids:
        raise NotFoundError(
            "One or more event members do not belong to this clan: "
            + ", ".join(missing_member_ids)
        )


async def list_custom_events(
    uow: UnitOfWorkPort, clan_id: UUID, *, skip: int = 0, limit: int = 100
) -> list[CustomEventRecord]:
    return await uow.custom_events.list(clan_id, skip=skip, limit=limit)


async def get_custom_event(
    uow: UnitOfWorkPort, event_id: UUID, clan_id: UUID
) -> CustomEventRecord:
    event = await uow.custom_events.get(event_id, clan_id)
    if event is None:
        raise NotFoundError("Event not found")
    return event


async def create_custom_event(
    uow: UnitOfWorkPort,
    *,
    clan_id: UUID,
    created_by: UUID,
    data: CreateCustomEvent,
) -> CustomEventRecord:
    await _validate_event_member_ids(uow, clan_id, data.member_ids)
    event = await uow.custom_events.create(clan_id, created_by, data)
    await uow.commit()
    return event


async def update_custom_event(
    uow: UnitOfWorkPort,
    *,
    event_id: UUID,
    clan_id: UUID,
    data: UpdateCustomEvent,
) -> CustomEventRecord:
    if await uow.custom_events.get(event_id, clan_id) is None:
        raise NotFoundError("Event not found")
    if "member_ids" in data.fields_set and data.member_ids is not None:
        await _validate_event_member_ids(uow, clan_id, data.member_ids)
    event = await uow.custom_events.update(event_id, clan_id, data)
    await uow.commit()
    return event


async def delete_custom_event(
    uow: UnitOfWorkPort, event_id: UUID, clan_id: UUID
) -> None:
    deleted = await uow.custom_events.delete(event_id, clan_id)
    if not deleted:
        raise NotFoundError("Event not found")
    await uow.commit()
