from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.event_member import EventMember
from app.models.member import Member
from app.repositories.base import ClanScopedRepository
from app.schemas.custom_event import CustomEventCreate, CustomEventUpdate


class EventRepository(ClanScopedRepository[Event, CustomEventCreate, CustomEventUpdate]):
    async def get_existing_member_ids(
        self, db: AsyncSession, clan_id: UUID, member_ids: list[UUID]
    ) -> set[UUID]:
        unique_member_ids = tuple(dict.fromkeys(member_ids))
        if not unique_member_ids:
            return set()

        result = await db.execute(
            select(Member.id).where(
                Member.clan_id == clan_id,
                Member.id.in_(unique_member_ids),
            )
        )
        return {row[0] for row in result.all()}

    async def create_with_members(
        self,
        db: AsyncSession,
        obj_in: CustomEventCreate,
        clan_id: UUID,
        created_by: UUID | None,
    ) -> Event:
        data = obj_in.model_dump(exclude={"member_ids"})
        data["clan_id"] = clan_id
        data["created_by"] = created_by
        db_obj = Event(**data)
        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)

        for mid in obj_in.member_ids:
            db.add(EventMember(event_id=db_obj.id, member_id=mid))
        await db.flush()
        await db.refresh(db_obj)
        return db_obj

    async def update_with_members(
        self, db: AsyncSession, db_obj: Event, obj_in: CustomEventUpdate
    ) -> Event:
        update_data = obj_in.model_dump(exclude_unset=True, exclude={"member_ids"})
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        db.add(db_obj)

        if obj_in.member_ids is not None:
            await db.execute(
                delete(EventMember).where(EventMember.event_id == db_obj.id)
            )
            for mid in obj_in.member_ids:
                db.add(EventMember(event_id=db_obj.id, member_id=mid))

        await db.flush()
        await db.refresh(db_obj)
        return db_obj

    async def get_member_ids(self, db: AsyncSession, event_id: UUID) -> list[UUID]:
        result = await db.execute(
            select(EventMember.member_id).where(EventMember.event_id == event_id)
        )
        return [row[0] for row in result.all()]


event_repo = EventRepository(Event)
