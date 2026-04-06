from __future__ import annotations

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.repository.mappers import create_fields, update_fields
from app.adapters.repository.models.event import Event
from app.adapters.repository.models.event_member import EventMember
from app.adapters.repository.models.member import Member
from app.core.models.custom_events import (
    CreateCustomEvent,
    CustomEventRecord,
    UpdateCustomEvent,
)
from app.core.ports.custom_events import CustomEventRepositoryPort


def _to_custom_event_record(event: Event, member_ids: list[UUID]) -> CustomEventRecord:
    return CustomEventRecord(
        id=event.id,
        clan_id=event.clan_id,
        title=event.title,
        description=event.description,
        event_type=event.event_type,
        event_year=event.event_year,
        event_month=event.event_month,
        event_day=event.event_day,
        is_recurring=event.is_recurring,
        created_by=event.created_by,
        member_ids=member_ids,
        created_at=event.created_at,
        updated_at=event.updated_at,
    )


class SqlAlchemyCustomEventRepository(CustomEventRepositoryPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def list(
        self, clan_id: UUID, *, skip: int = 0, limit: int = 100
    ) -> list[CustomEventRecord]:
        result = await self._session.execute(
            select(Event)
            .where(Event.clan_id == clan_id)
            .order_by(Event.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        events = list(result.scalars().all())
        records: list[CustomEventRecord] = []
        for event in events:
            member_ids = await self._get_member_ids(event.id)
            records.append(_to_custom_event_record(event, member_ids))
        return records

    async def get(self, event_id: UUID, clan_id: UUID) -> CustomEventRecord | None:
        result = await self._session.execute(
            select(Event).where(Event.id == event_id, Event.clan_id == clan_id)
        )
        event = result.scalars().first()
        if event is None:
            return None
        member_ids = await self._get_member_ids(event.id)
        return _to_custom_event_record(event, member_ids)

    async def get_existing_member_ids(
        self, clan_id: UUID, member_ids: list[UUID]
    ) -> set[UUID]:
        unique_member_ids = tuple(dict.fromkeys(member_ids))
        if not unique_member_ids:
            return set()

        result = await self._session.execute(
            select(Member.id).where(
                Member.clan_id == clan_id,
                Member.id.in_(unique_member_ids),
            )
        )
        return {row[0] for row in result.all()}

    async def create(
        self,
        clan_id: UUID,
        created_by: UUID | None,
        data: CreateCustomEvent,
    ) -> CustomEventRecord:
        payload = create_fields(data)
        member_ids = payload.pop("member_ids", [])
        payload["clan_id"] = clan_id
        payload["created_by"] = created_by
        event = Event(**payload)
        self._session.add(event)
        await self._session.flush()
        await self._session.refresh(event)

        for member_id in member_ids:
            self._session.add(EventMember(event_id=event.id, member_id=member_id))

        await self._session.flush()
        await self._session.refresh(event)
        return _to_custom_event_record(event, list(member_ids))

    async def update(
        self,
        event_id: UUID,
        clan_id: UUID,
        data: UpdateCustomEvent,
    ) -> CustomEventRecord:
        result = await self._session.execute(
            select(Event).where(Event.id == event_id, Event.clan_id == clan_id)
        )
        event = result.scalars().first()
        if event is None:
            raise ValueError(f"Event {event_id} not found")

        changes = update_fields(data)
        member_ids = changes.pop("member_ids", None)
        for field_name, value in changes.items():
            setattr(event, field_name, value)
        self._session.add(event)

        if "member_ids" in data.fields_set:
            await self._session.execute(
                delete(EventMember).where(EventMember.event_id == event.id)
            )
            for member_id in member_ids or []:
                self._session.add(EventMember(event_id=event.id, member_id=member_id))

        await self._session.flush()
        await self._session.refresh(event)
        current_member_ids = await self._get_member_ids(event.id)
        return _to_custom_event_record(event, current_member_ids)

    async def delete(self, event_id: UUID, clan_id: UUID) -> bool:
        result = await self._session.execute(
            select(Event).where(Event.id == event_id, Event.clan_id == clan_id)
        )
        event = result.scalars().first()
        if event is None:
            return False
        await self._session.delete(event)
        await self._session.flush()
        return True

    async def _get_member_ids(self, event_id: UUID) -> list[UUID]:
        result = await self._session.execute(
            select(EventMember.member_id).where(EventMember.event_id == event_id)
        )
        return [row[0] for row in result.all()]
