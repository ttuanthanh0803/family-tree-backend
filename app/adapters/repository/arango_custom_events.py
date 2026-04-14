from __future__ import annotations

from uuid import UUID

from arangoasync.database import StandardDatabase

from app.adapters.repository.arango_common import (
    iso_now,
    new_uuid,
    parse_datetime,
    run_aql,
)
from app.core.models.custom_events import (
    CreateCustomEvent,
    CustomEventRecord,
    UpdateCustomEvent,
)
from app.core.ports.custom_events import CustomEventRepositoryPort
from app.infrastructure.arango import ARANGO_COLLECTIONS


def _to_custom_event_record(doc: dict) -> CustomEventRecord:
    return CustomEventRecord(
        id=UUID(doc["_key"]),
        clan_id=UUID(doc["clan_id"]),
        title=doc["title"],
        description=doc.get("description"),
        event_type=doc["event_type"],
        event_year=doc.get("event_year"),
        event_month=doc.get("event_month"),
        event_day=doc.get("event_day"),
        is_recurring=bool(doc.get("is_recurring", False)),
        created_by=UUID(doc["created_by"]) if doc.get("created_by") else None,
        person_ids=[UUID(person_id) for person_id in doc.get("person_ids", [])],
        created_at=parse_datetime(doc.get("created_at")),
        updated_at=parse_datetime(doc.get("updated_at")),
    )


class ArangoCustomEventRepository(CustomEventRepositoryPort):
    def __init__(self, db: StandardDatabase):
        self._db = db
        self._collection = db.collection(ARANGO_COLLECTIONS.custom_events)

    async def list(
        self, clan_id: UUID, *, skip: int = 0, limit: int = 100
    ) -> list[CustomEventRecord]:
        docs = await run_aql(
            self._db,
            f"""
            FOR doc IN {ARANGO_COLLECTIONS.custom_events}
                FILTER doc.clan_id == @clan_id
                SORT doc.created_at DESC
                LIMIT @skip, @limit
                RETURN doc
            """,
            bind_vars={"clan_id": str(clan_id), "skip": skip, "limit": limit},
        )
        return [_to_custom_event_record(doc) for doc in docs]

    async def get(self, event_id: UUID, clan_id: UUID) -> CustomEventRecord | None:
        doc = await self._collection.get(str(event_id))
        if not doc or doc.get("clan_id") != str(clan_id):
            return None
        return _to_custom_event_record(doc)

    async def get_existing_person_ids(
        self, clan_id: UUID, person_ids: list[UUID]
    ) -> set[UUID]:
        if not person_ids:
            return set()
        rows = await run_aql(
            self._db,
            f"""
            FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                FILTER edge._to == @clan_doc_id
                FILTER PARSE_IDENTIFIER(edge._from).key IN @person_keys
                RETURN PARSE_IDENTIFIER(edge._from).key
            """,
            bind_vars={
                "clan_doc_id": f"{ARANGO_COLLECTIONS.clan_refs}/{clan_id}",
                "person_keys": [str(person_id) for person_id in person_ids],
            },
        )
        return {UUID(item) for item in rows}

    async def create(
        self,
        clan_id: UUID,
        created_by: UUID | None,
        data: CreateCustomEvent,
    ) -> CustomEventRecord:
        event_id = new_uuid()
        timestamp = iso_now()
        await self._collection.insert(
            {
                "_key": str(event_id),
                "clan_id": str(clan_id),
                "title": data.title,
                "description": data.description,
                "event_type": data.event_type,
                "event_year": data.event_year,
                "event_month": data.event_month,
                "event_day": data.event_day,
                "is_recurring": data.is_recurring,
                "created_by": str(created_by) if created_by else None,
                "person_ids": [str(person_id) for person_id in data.person_ids],
                "created_at": timestamp,
                "updated_at": timestamp,
            }
        )
        created = await self.get(event_id, clan_id)
        if created is None:
            raise ValueError(f"Event {event_id} not found after creation")
        return created

    async def update(
        self,
        event_id: UUID,
        clan_id: UUID,
        data: UpdateCustomEvent,
    ) -> CustomEventRecord:
        changes = {
            field_name: getattr(data, field_name)
            for field_name in data.fields_set
        }
        if "person_ids" in changes and changes["person_ids"] is not None:
            changes["person_ids"] = [str(person_id) for person_id in changes["person_ids"]]
        changes["_key"] = str(event_id)
        changes["updated_at"] = iso_now()
        await self._collection.update(changes, keep_null=True)
        updated = await self.get(event_id, clan_id)
        if updated is None:
            raise ValueError(f"Event {event_id} not found after update")
        return updated

    async def delete(self, event_id: UUID, clan_id: UUID) -> bool:
        if not await self.get(event_id, clan_id):
            return False
        await self._collection.delete(str(event_id), ignore_missing=True)
        return True
