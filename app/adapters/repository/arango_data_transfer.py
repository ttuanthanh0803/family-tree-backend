from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

from arangoasync.database import StandardDatabase

from app.adapters.repository.arango_common import (
    clan_document_id,
    iso_now,
    person_document_id,
    run_aql,
)
from app.core.models.data_transfer import (
    ExportDataset,
    ImportDataset,
    ImportedMemberRecord,
    ImportedRelationshipRecord,
)
from app.core.ports.data_transfer import DataTransferPort
from app.infrastructure.arango import ARANGO_COLLECTIONS


class ArangoDataTransferRepository(DataTransferPort):
    def __init__(self, db: StandardDatabase):
        self._db = db
        self._persons = db.collection(ARANGO_COLLECTIONS.persons)
        self._affiliations = db.collection(ARANGO_COLLECTIONS.affiliations)
        self._kinships = db.collection(ARANGO_COLLECTIONS.kinships)
        self._clan_refs = db.collection(ARANGO_COLLECTIONS.clan_refs)

    async def export_clan(self, clan_id: UUID) -> ExportDataset:
        people = await run_aql(
            self._db,
            f"""
            FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                FILTER edge._to == @clan_doc_id
                LET doc = DOCUMENT(edge._from)
                FILTER doc != null
                RETURN doc
            """,
            bind_vars={"clan_doc_id": clan_document_id(clan_id)},
        )
        person_keys = [person["_key"] for person in people]
        relationships = await run_aql(
            self._db,
            f"""
            FOR edge IN {ARANGO_COLLECTIONS.kinships}
                FILTER PARSE_IDENTIFIER(edge._from).key IN @person_keys
                FILTER PARSE_IDENTIFIER(edge._to).key IN @person_keys
                RETURN edge
            """,
            bind_vars={"person_keys": person_keys},
        )
        return ExportDataset(
            version=2,
            timestamp=datetime.now(timezone.utc),
            persons=[
                ImportedMemberRecord(
                    id=UUID(person["_key"]),
                    full_name=person["full_name"],
                    gender=person["gender"],
                    birth_year=person.get("birth_year"),
                    birth_month=person.get("birth_month"),
                    birth_day=person.get("birth_day"),
                    death_year=person.get("death_year"),
                    death_month=person.get("death_month"),
                    death_day=person.get("death_day"),
                    death_month_lunar=person.get("death_month_lunar"),
                    death_day_lunar=person.get("death_day_lunar"),
                    is_deceased=bool(person.get("is_deceased", False)),
                    is_in_law=bool(person.get("is_in_law", False)),
                    birth_order=person.get("birth_order"),
                    generation=person.get("generation"),
                    other_names=person.get("other_names"),
                    avatar_url=person.get("avatar_url"),
                    note=person.get("note"),
                    phone_number=person.get("phone_number"),
                    occupation=person.get("occupation"),
                    current_residence=person.get("current_residence"),
                )
                for person in people
            ],
            relationships=[
                ImportedRelationshipRecord(
                    id=UUID(edge["_key"]),
                    type=edge["type"],
                    person_a_id=UUID(edge["_from"].split("/", 1)[1]),
                    person_b_id=UUID(edge["_to"].split("/", 1)[1]),
                    note=edge.get("note"),
                    event_year=edge.get("event_year"),
                    event_month=edge.get("event_month"),
                    event_day=edge.get("event_day"),
                    end_year=edge.get("end_year"),
                    end_month=edge.get("end_month"),
                    end_day=edge.get("end_day"),
                    is_active=bool(edge.get("is_active", True)),
                )
                for edge in relationships
            ],
        )

    async def import_clan(self, clan_id: UUID, dataset: ImportDataset) -> None:
        await self._clan_refs.insert(
            {"_key": str(clan_id), "clan_id": str(clan_id), "updated_at": iso_now()},
            overwrite=True,
        )
        current_person_keys = await run_aql(
            self._db,
            f"""
            FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                FILTER edge._to == @clan_doc_id
                RETURN PARSE_IDENTIFIER(edge._from).key
            """,
            bind_vars={"clan_doc_id": clan_document_id(clan_id)},
        )

        if current_person_keys:
            cleanup_vars = {
                "clan_id": str(clan_id),
                "clan_doc_id": clan_document_id(clan_id),
                "person_keys": current_person_keys,
            }
            await run_aql(
                self._db,
                f"""
                FOR event IN {ARANGO_COLLECTIONS.custom_events}
                    FILTER event.clan_id == @clan_id
                    REMOVE event IN {ARANGO_COLLECTIONS.custom_events}
                """,
                bind_vars=cleanup_vars,
            )
            await run_aql(
                self._db,
                f"""
                FOR edge IN {ARANGO_COLLECTIONS.kinships}
                    FILTER PARSE_IDENTIFIER(edge._from).key IN @person_keys
                    FILTER PARSE_IDENTIFIER(edge._to).key IN @person_keys
                    REMOVE edge IN {ARANGO_COLLECTIONS.kinships}
                """,
                bind_vars=cleanup_vars,
            )
            await run_aql(
                self._db,
                f"""
                FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                    FILTER edge._to == @clan_doc_id
                    REMOVE edge IN {ARANGO_COLLECTIONS.affiliations}
                """,
                bind_vars=cleanup_vars,
            )
            await run_aql(
                self._db,
                f"""
                FOR key IN @person_keys
                    LET hasAffiliations = LENGTH(
                        FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                            FILTER PARSE_IDENTIFIER(edge._from).key == key
                            LIMIT 1
                            RETURN 1
                    ) > 0
                    FILTER NOT hasAffiliations
                    REMOVE key IN {ARANGO_COLLECTIONS.persons}
                """,
                bind_vars={"person_keys": current_person_keys},
            )

        for person in dataset.persons:
            await self._persons.insert(
                {
                    "_key": str(person.id),
                    "full_name": person.full_name,
                    "gender": person.gender,
                    "birth_year": person.birth_year,
                    "birth_month": person.birth_month,
                    "birth_day": person.birth_day,
                    "death_year": person.death_year,
                    "death_month": person.death_month,
                    "death_day": person.death_day,
                    "death_month_lunar": person.death_month_lunar,
                    "death_day_lunar": person.death_day_lunar,
                    "is_deceased": person.is_deceased,
                    "is_in_law": person.is_in_law,
                    "birth_order": person.birth_order,
                    "generation": person.generation,
                    "other_names": person.other_names,
                    "avatar_url": person.avatar_url,
                    "note": person.note,
                    "phone_number": person.phone_number,
                    "occupation": person.occupation,
                    "current_residence": person.current_residence,
                    "created_at": iso_now(),
                    "updated_at": iso_now(),
                },
                overwrite=True,
            )
            await self._affiliations.insert(
                {
                    "_key": f"{person.id}:{clan_id}",
                    "_from": person_document_id(person.id),
                    "_to": clan_document_id(clan_id),
                    "kind": "imported",
                    "is_primary": True,
                    "created_at": iso_now(),
                    "updated_at": iso_now(),
                },
                overwrite=True,
            )

        for relationship in dataset.relationships:
            relationship_id = relationship.id or uuid4()
            await self._kinships.insert(
                {
                    "_key": str(relationship_id),
                    "_from": person_document_id(relationship.person_a_id),
                    "_to": person_document_id(relationship.person_b_id),
                    "type": relationship.type,
                    "note": relationship.note,
                    "event_year": relationship.event_year,
                    "event_month": relationship.event_month,
                    "event_day": relationship.event_day,
                    "end_year": relationship.end_year,
                    "end_month": relationship.end_month,
                    "end_day": relationship.end_day,
                    "is_active": relationship.is_active,
                    "created_at": iso_now(),
                    "updated_at": iso_now(),
                },
                overwrite=True,
            )
