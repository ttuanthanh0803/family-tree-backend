from __future__ import annotations

from typing import Any
from uuid import UUID

from arangoasync.database import StandardDatabase

from app.adapters.repository.arango_common import (
    clan_document_id,
    iso_now,
    new_uuid,
    person_document_id,
    run_aql,
    to_affiliation_record,
    to_person_record,
)
from app.core.models.persons import CreatePerson, PersonRecord, UpdatePerson
from app.core.ports.persons import PersonRepositoryPort
from app.infrastructure.arango import ARANGO_COLLECTIONS


class ArangoPersonRepository(PersonRepositoryPort):
    def __init__(self, db: StandardDatabase):
        self._db = db
        self._persons = db.collection(ARANGO_COLLECTIONS.persons)
        self._affiliations = db.collection(ARANGO_COLLECTIONS.affiliations)
        self._clan_refs = db.collection(ARANGO_COLLECTIONS.clan_refs)
        self._aliases = db.collection(ARANGO_COLLECTIONS.aliases)

    async def _resolve_person_id(self, person_id: UUID) -> UUID:
        alias = await self._aliases.get(str(person_id))
        if alias and alias.get("person_id"):
            return UUID(alias["person_id"])
        return person_id

    async def _ensure_clan_ref(self, clan_id: UUID) -> None:
        await self._clan_refs.insert(
            {
                "_key": str(clan_id),
                "clan_id": str(clan_id),
                "updated_at": iso_now(),
            },
            overwrite=True,
        )

    async def _get_affiliations_map(
        self, person_ids: list[UUID]
    ) -> dict[UUID, list[dict[str, Any]]]:
        if not person_ids:
            return {}
        rows = await run_aql(
            self._db,
            f"""
            FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                FILTER edge._from IN @person_doc_ids
                RETURN {{
                    person_id: PARSE_IDENTIFIER(edge._from).key,
                    clan_id: PARSE_IDENTIFIER(edge._to).key,
                    kind: edge.kind,
                    is_primary: edge.is_primary
                }}
            """,
            bind_vars={
                "person_doc_ids": [person_document_id(person_id) for person_id in person_ids]
            },
        )
        result: dict[UUID, list[dict[str, Any]]] = {person_id: [] for person_id in person_ids}
        for row in rows:
            result[UUID(row["person_id"])].append(row)
        return result

    async def _hydrate(self, docs: list[dict[str, Any]], viewer_clan_id: UUID) -> list[PersonRecord]:
        person_ids = [UUID(doc["_key"]) for doc in docs]
        affiliations_map = await self._get_affiliations_map(person_ids)
        return [
            to_person_record(
                doc,
                affiliations=[
                    to_affiliation_record(item)
                    for item in affiliations_map.get(UUID(doc["_key"]), [])
                ],
                viewer_clan_id=viewer_clan_id,
            )
            for doc in docs
        ]

    async def _is_visible(self, person_id: UUID, viewer_clan_id: UUID) -> bool:
        rows = await run_aql(
            self._db,
            f"""
            LET target = @target_person_doc_id
            LET viewerClan = @viewer_clan_doc_id
            LET directAccess = LENGTH(
                FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                    FILTER edge._from == target
                    FILTER edge._to == viewerClan
                    LIMIT 1
                    RETURN 1
            ) > 0
            LET clanRoots = (
                FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                    FILTER edge._to == viewerClan
                    RETURN edge._from
            )
            LET graphAccess = LENGTH(
                FOR start IN clanRoots
                    FOR vertex IN 1..4 ANY start {ARANGO_COLLECTIONS.kinships}
                        OPTIONS {{ bfs: true, uniqueVertices: "path" }}
                        FILTER vertex._id == target
                        LIMIT 1
                        RETURN 1
            ) > 0
            RETURN directAccess OR graphAccess
            """,
            bind_vars={
                "target_person_doc_id": person_document_id(person_id),
                "viewer_clan_doc_id": clan_document_id(viewer_clan_id),
            },
        )
        return bool(rows and rows[0])

    async def get(self, person_id: UUID, viewer_clan_id: UUID) -> PersonRecord | None:
        canonical_person_id = await self._resolve_person_id(person_id)
        if not await self._is_visible(canonical_person_id, viewer_clan_id):
            return None
        document = await self._persons.get(str(canonical_person_id))
        if not document:
            return None
        hydrated = await self._hydrate([document], viewer_clan_id)
        return hydrated[0] if hydrated else None

    async def list(
        self,
        clan_id: UUID,
        *,
        skip: int = 0,
        limit: int = 100,
        search: str | None = None,
    ) -> list[PersonRecord]:
        docs = await run_aql(
            self._db,
            f"""
            FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                FILTER edge._to == @clan_doc_id
                LET doc = DOCUMENT(edge._from)
                FILTER doc != null
                FILTER @search == null
                    OR CONTAINS(LOWER(doc.full_name), LOWER(@search))
                    OR (doc.phone_number != null AND CONTAINS(LOWER(doc.phone_number), LOWER(@search)))
                SORT doc.full_name ASC, doc.created_at ASC
                LIMIT @skip, @limit
                RETURN DISTINCT doc
            """,
            bind_vars={
                "clan_doc_id": clan_document_id(clan_id),
                "search": search.strip() if search else None,
                "skip": skip,
                "limit": limit,
            },
        )
        return await self._hydrate(docs, clan_id)

    async def search_visible(
        self,
        clan_id: UUID,
        *,
        query: str | None = None,
        anchor_person_id: UUID | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[PersonRecord]:
        docs = await run_aql(
            self._db,
            f"""
            LET anchorSeeds = (
                @anchor_person_doc_id != null
                    ? [@anchor_person_doc_id]
                    : (
                        FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                            FILTER edge._to == @clan_doc_id
                            RETURN edge._from
                    )
            )
            LET visibleIds = UNIQUE(
                APPEND(
                    anchorSeeds,
                    FLATTEN(
                        FOR start IN anchorSeeds
                            RETURN (
                                FOR vertex, edge, path IN 1..4 ANY start {ARANGO_COLLECTIONS.kinships}
                                    OPTIONS {{ bfs: true, uniqueVertices: "path" }}
                                    RETURN vertex._id
                            )
                    )
                )
            )
            FOR docId IN visibleIds
                LET doc = DOCUMENT(docId)
                FILTER doc != null
                FILTER @query == null
                    OR CONTAINS(LOWER(doc.full_name), LOWER(@query))
                    OR (doc.phone_number != null AND CONTAINS(LOWER(doc.phone_number), LOWER(@query)))
                SORT doc.full_name ASC, doc.created_at ASC
                LIMIT @skip, @limit
                RETURN doc
            """,
            bind_vars={
                "anchor_person_doc_id": (
                    person_document_id(await self._resolve_person_id(anchor_person_id))
                    if anchor_person_id
                    else None
                ),
                "clan_doc_id": clan_document_id(clan_id),
                "query": query.strip() if query else None,
                "skip": skip,
                "limit": limit,
            },
        )
        return await self._hydrate(docs, clan_id)

    async def get_by_phone(self, phone_number: str) -> PersonRecord | None:
        docs = await run_aql(
            self._db,
            f"""
            FOR doc IN {ARANGO_COLLECTIONS.persons}
                FILTER doc.phone_number == @phone_number
                SORT doc.updated_at DESC
                LIMIT 1
                RETURN doc
            """,
            bind_vars={"phone_number": phone_number},
        )
        if not docs:
            return None
        affiliations = await self._hydrate(docs, UUID("00000000-0000-0000-0000-000000000000"))
        return affiliations[0]

    async def find_similar(
        self,
        *,
        full_name: str,
        birth_year: int | None,
        exclude_person_id: UUID | None = None,
    ) -> list[PersonRecord]:
        docs = await run_aql(
            self._db,
            f"""
            FOR doc IN {ARANGO_COLLECTIONS.persons}
                FILTER LOWER(doc.full_name) == LOWER(@full_name)
                FILTER @birth_year == null OR doc.birth_year == @birth_year
                FILTER @exclude_person_id == null OR doc._key != @exclude_person_id
                LIMIT 10
                RETURN doc
            """,
            bind_vars={
                "full_name": full_name,
                "birth_year": birth_year,
                "exclude_person_id": str(exclude_person_id) if exclude_person_id else None,
            },
        )
        return await self._hydrate(docs, UUID("00000000-0000-0000-0000-000000000000"))

    async def get_existing_ids(self, clan_id: UUID, person_ids: list[UUID]) -> set[UUID]:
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
                "clan_doc_id": clan_document_id(clan_id),
                "person_keys": [str(person_id) for person_id in person_ids],
            },
        )
        return {UUID(item) for item in rows}

    async def has_affiliation(self, person_id: UUID, clan_id: UUID) -> bool:
        canonical_person_id = await self._resolve_person_id(person_id)
        rows = await run_aql(
            self._db,
            f"""
            FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                FILTER edge._from == @person_doc_id
                FILTER edge._to == @clan_doc_id
                LIMIT 1
                RETURN 1
            """,
            bind_vars={
                "person_doc_id": person_document_id(canonical_person_id),
                "clan_doc_id": clan_document_id(clan_id),
            },
        )
        return bool(rows)

    async def ensure_affiliation(
        self,
        person_id: UUID,
        clan_id: UUID,
        *,
        kind: str,
        is_primary: bool = False,
    ) -> PersonRecord:
        canonical_person_id = await self._resolve_person_id(person_id)
        await self._ensure_clan_ref(clan_id)
        edge_key = f"{canonical_person_id}:{clan_id}"
        await self._affiliations.insert(
            {
                "_key": edge_key,
                "_from": person_document_id(canonical_person_id),
                "_to": clan_document_id(clan_id),
                "kind": kind,
                "is_primary": is_primary,
                "created_at": iso_now(),
                "updated_at": iso_now(),
            },
            overwrite=True,
        )
        person = await self.get(canonical_person_id, clan_id)
        if person is None:
            raise ValueError(f"Person {canonical_person_id} not found after affiliation")
        return person

    async def create(self, data: CreatePerson) -> PersonRecord:
        await self._ensure_clan_ref(data.clan_id)
        person_id = new_uuid()
        timestamp = iso_now()
        await self._persons.insert(
            {
                "_key": str(person_id),
                "full_name": data.full_name,
                "gender": data.gender,
                "birth_year": data.birth_year,
                "birth_month": data.birth_month,
                "birth_day": data.birth_day,
                "death_year": data.death_year,
                "death_month": data.death_month,
                "death_day": data.death_day,
                "death_month_lunar": data.death_month_lunar,
                "death_day_lunar": data.death_day_lunar,
                "is_deceased": data.is_deceased,
                "is_in_law": data.is_in_law,
                "birth_order": data.birth_order,
                "generation": data.generation,
                "other_names": data.other_names,
                "avatar_url": data.avatar_url,
                "note": data.note,
                "phone_number": data.phone_number,
                "occupation": data.occupation,
                "current_residence": data.current_residence,
                "created_at": timestamp,
                "updated_at": timestamp,
            }
        )
        await self._affiliations.insert(
            {
                "_key": f"{person_id}:{data.clan_id}",
                "_from": person_document_id(person_id),
                "_to": clan_document_id(data.clan_id),
                "kind": data.affiliation_kind,
                "is_primary": data.is_primary,
                "created_at": timestamp,
                "updated_at": timestamp,
            }
        )
        person = await self.get(person_id, data.clan_id)
        if person is None:
            raise ValueError(f"Person {person_id} not found after creation")
        return person

    async def update(
        self, person_id: UUID, viewer_clan_id: UUID, data: UpdatePerson
    ) -> PersonRecord:
        canonical_person_id = await self._resolve_person_id(person_id)
        if not await self.has_affiliation(canonical_person_id, viewer_clan_id):
            raise ValueError("Person is not editable in this clan")
        changes = {
            field_name: getattr(data, field_name)
            for field_name in data.fields_set
        }
        changes["_key"] = str(canonical_person_id)
        changes["updated_at"] = iso_now()
        await self._persons.update(changes, keep_null=True)
        person = await self.get(canonical_person_id, viewer_clan_id)
        if person is None:
            raise ValueError(f"Person {canonical_person_id} not found after update")
        return person

    async def delete(self, person_id: UUID, viewer_clan_id: UUID) -> bool:
        canonical_person_id = await self._resolve_person_id(person_id)
        if not await self.has_affiliation(canonical_person_id, viewer_clan_id):
            return False

        await run_aql(
            self._db,
            f"""
            FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                FILTER edge._from == @person_doc_id
                FILTER edge._to == @clan_doc_id
                REMOVE edge IN {ARANGO_COLLECTIONS.affiliations}
            """,
            bind_vars={
                "person_doc_id": person_document_id(canonical_person_id),
                "clan_doc_id": clan_document_id(viewer_clan_id),
            },
        )

        remaining_affiliations = await run_aql(
            self._db,
            f"""
            FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                FILTER edge._from == @person_doc_id
                LIMIT 1
                RETURN 1
            """,
            bind_vars={"person_doc_id": person_document_id(canonical_person_id)},
        )
        if remaining_affiliations:
            return True

        person_vars = {
            "person_doc_id": person_document_id(canonical_person_id),
            "person_key": str(canonical_person_id),
        }
        await run_aql(
            self._db,
            f"""
            FOR edge IN {ARANGO_COLLECTIONS.kinships}
                FILTER edge._from == @person_doc_id OR edge._to == @person_doc_id
                REMOVE edge IN {ARANGO_COLLECTIONS.kinships}
            """,
            bind_vars=person_vars,
        )
        await run_aql(
            self._db,
            f"""
            FOR candidate IN {ARANGO_COLLECTIONS.merge_candidates}
                FILTER @person_key IN candidate.person_ids
                REMOVE candidate IN {ARANGO_COLLECTIONS.merge_candidates}
            """,
            bind_vars=person_vars,
        )
        await run_aql(
            self._db,
            f"""
            FOR event IN {ARANGO_COLLECTIONS.custom_events}
                FILTER @person_key IN event.person_ids
                UPDATE event WITH {{
                    person_ids: REMOVE_VALUE(event.person_ids, @person_key)
                }} IN {ARANGO_COLLECTIONS.custom_events}
            """,
            bind_vars=person_vars,
        )
        await run_aql(
            self._db,
            f"REMOVE @person_key IN {ARANGO_COLLECTIONS.persons}",
            bind_vars=person_vars,
        )
        return True
