from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from arangoasync.cursor import Cursor
from arangoasync.database import StandardDatabase

from app.core.models.kinships import KinshipRecord
from app.core.models.persons import PersonAffiliationRecord, PersonRecord
from app.infrastructure.arango import ARANGO_COLLECTIONS


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_now() -> str:
    return utc_now().isoformat()


def new_uuid() -> UUID:
    return uuid4()


def person_document_id(person_id: UUID | str) -> str:
    return f"{ARANGO_COLLECTIONS.persons}/{person_id}"


def clan_document_id(clan_id: UUID | str) -> str:
    return f"{ARANGO_COLLECTIONS.clan_refs}/{clan_id}"


def parse_datetime(value: str | datetime | None) -> datetime:
    if isinstance(value, datetime):
        return value
    if value is None:
        return utc_now()
    return datetime.fromisoformat(value)


async def collect_cursor(cursor: Cursor[Any]) -> list[Any]:
    async with cursor:
        return [item async for item in cursor]


async def run_aql(
    db: StandardDatabase,
    query: str,
    *,
    bind_vars: dict[str, Any] | None = None,
) -> list[Any]:
    cursor = await db.aql.execute(query, bind_vars=bind_vars or {})
    return await collect_cursor(cursor)


def to_affiliation_record(doc: dict[str, Any]) -> PersonAffiliationRecord:
    return PersonAffiliationRecord(
        clan_id=UUID(doc["clan_id"]),
        kind=doc["kind"],
        is_primary=bool(doc.get("is_primary", False)),
    )


def to_person_record(
    doc: dict[str, Any],
    *,
    affiliations: list[PersonAffiliationRecord],
    viewer_clan_id: UUID,
) -> PersonRecord:
    return PersonRecord(
        id=UUID(doc["_key"]),
        full_name=doc["full_name"],
        gender=doc["gender"],
        birth_year=doc.get("birth_year"),
        birth_month=doc.get("birth_month"),
        birth_day=doc.get("birth_day"),
        death_year=doc.get("death_year"),
        death_month=doc.get("death_month"),
        death_day=doc.get("death_day"),
        death_month_lunar=doc.get("death_month_lunar"),
        death_day_lunar=doc.get("death_day_lunar"),
        is_deceased=bool(doc.get("is_deceased", False)),
        is_in_law=bool(doc.get("is_in_law", False)),
        birth_order=doc.get("birth_order"),
        generation=doc.get("generation"),
        other_names=doc.get("other_names"),
        avatar_url=doc.get("avatar_url"),
        note=doc.get("note"),
        phone_number=doc.get("phone_number"),
        occupation=doc.get("occupation"),
        current_residence=doc.get("current_residence"),
        created_at=parse_datetime(doc.get("created_at")),
        updated_at=parse_datetime(doc.get("updated_at")),
        affiliations=affiliations,
        can_edit=any(item.clan_id == viewer_clan_id for item in affiliations),
    )


def to_kinship_record(doc: dict[str, Any]) -> KinshipRecord:
    return KinshipRecord(
        id=UUID(doc["_key"]),
        type=doc["type"],
        person_a_id=UUID(doc["_from"].split("/", 1)[1]),
        person_b_id=UUID(doc["_to"].split("/", 1)[1]),
        note=doc.get("note"),
        event_year=doc.get("event_year"),
        event_month=doc.get("event_month"),
        event_day=doc.get("event_day"),
        end_year=doc.get("end_year"),
        end_month=doc.get("end_month"),
        end_day=doc.get("end_day"),
        is_active=bool(doc.get("is_active", True)),
        created_at=parse_datetime(doc.get("created_at")),
        updated_at=parse_datetime(doc.get("updated_at")),
    )
