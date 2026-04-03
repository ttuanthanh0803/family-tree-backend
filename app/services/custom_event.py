from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AppException, MemberNotFoundException
from app.models.event import Event
from app.repositories.event import event_repo
from app.schemas.custom_event import (
    CustomEventCreate,
    CustomEventResponse,
    CustomEventUpdate,
)


async def _validate_event_member_ids(
    db: AsyncSession, clan_id: UUID, member_ids: list[UUID]
) -> None:
    existing_member_ids = await event_repo.get_existing_member_ids(
        db, clan_id, member_ids
    )
    missing_member_ids = [
        str(member_id)
        for member_id in dict.fromkeys(member_ids)
        if member_id not in existing_member_ids
    ]
    if missing_member_ids:
        raise MemberNotFoundException(
            "One or more event members do not belong to this clan: "
            + ", ".join(missing_member_ids)
        )


async def get_custom_events(
    db: AsyncSession, clan_id: UUID, skip: int = 0, limit: int = 100
) -> list[CustomEventResponse]:
    events = await event_repo.get_multi_by_clan(db, clan_id, skip=skip, limit=limit)
    results = []
    for ev in events:
        member_ids = await event_repo.get_member_ids(db, ev.id)
        results.append(CustomEventResponse(
            id=ev.id,
            clan_id=ev.clan_id,
            title=ev.title,
            description=ev.description,
            event_type=ev.event_type,
            event_year=ev.event_year,
            event_month=ev.event_month,
            event_day=ev.event_day,
            is_recurring=ev.is_recurring,
            created_by=ev.created_by,
            member_ids=member_ids,
            created_at=ev.created_at,
            updated_at=ev.updated_at,
        ))
    return results


async def get_custom_event(
    db: AsyncSession, event_id: UUID, clan_id: UUID
) -> CustomEventResponse:
    ev = await event_repo.get_by_clan(db, event_id, clan_id)
    if not ev:
        raise AppException("Event not found", status_code=404)
    member_ids = await event_repo.get_member_ids(db, ev.id)
    return CustomEventResponse(
        id=ev.id,
        clan_id=ev.clan_id,
        title=ev.title,
        description=ev.description,
        event_type=ev.event_type,
        event_year=ev.event_year,
        event_month=ev.event_month,
        event_day=ev.event_day,
        is_recurring=ev.is_recurring,
        created_by=ev.created_by,
        member_ids=member_ids,
        created_at=ev.created_at,
        updated_at=ev.updated_at,
    )


async def create_custom_event(
    db: AsyncSession, event_in: CustomEventCreate, clan_id: UUID, created_by: UUID
) -> Event:
    await _validate_event_member_ids(db, clan_id, event_in.member_ids)
    result = await event_repo.create_with_members(db, event_in, clan_id, created_by)
    await db.commit()
    return result


async def update_custom_event(
    db: AsyncSession, event_id: UUID, event_in: CustomEventUpdate, clan_id: UUID
) -> Event:
    ev = await event_repo.get_by_clan(db, event_id, clan_id)
    if not ev:
        raise AppException("Event not found", status_code=404)
    if event_in.member_ids is not None:
        await _validate_event_member_ids(db, clan_id, event_in.member_ids)
    result = await event_repo.update_with_members(db, db_obj=ev, obj_in=event_in)
    await db.commit()
    return result


async def delete_custom_event(
    db: AsyncSession, event_id: UUID, clan_id: UUID
) -> None:
    success = await event_repo.delete_by_clan(db, event_id, clan_id)
    if not success:
        raise AppException("Event not found", status_code=404)
    await db.commit()
