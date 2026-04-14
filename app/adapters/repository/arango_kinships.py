from __future__ import annotations

from uuid import UUID

from arangoasync.database import StandardDatabase

from app.adapters.repository.arango_common import (
    iso_now,
    new_uuid,
    person_document_id,
    run_aql,
    to_kinship_record,
)
from app.core.models.kinships import CreateKinship, KinshipRecord, UpdateKinship
from app.core.ports.kinships import KinshipRepositoryPort
from app.infrastructure.arango import ARANGO_COLLECTIONS

SYMMETRIC_KINSHIP_TYPES = {"spouse", "marriage"}


class ArangoKinshipRepository(KinshipRepositoryPort):
    def __init__(self, db: StandardDatabase):
        self._db = db
        self._kinships = db.collection(ARANGO_COLLECTIONS.kinships)

    async def get(
        self, kinship_id: UUID, viewer_clan_id: UUID
    ) -> KinshipRecord | None:
        rows = await run_aql(
            self._db,
            f"""
            LET edge = DOCUMENT(@kinship_doc_id)
            FILTER edge != null
            LET personKeys = [
                PARSE_IDENTIFIER(edge._from).key,
                PARSE_IDENTIFIER(edge._to).key
            ]
            LET editableCount = LENGTH(
                FOR aff IN {ARANGO_COLLECTIONS.affiliations}
                    FILTER aff._to == @clan_doc_id
                    FILTER PARSE_IDENTIFIER(aff._from).key IN personKeys
                    RETURN 1
            )
            FILTER editableCount > 0
            RETURN edge
            """,
            bind_vars={
                "kinship_doc_id": f"{ARANGO_COLLECTIONS.kinships}/{kinship_id}",
                "clan_doc_id": f"{ARANGO_COLLECTIONS.clan_refs}/{viewer_clan_id}",
            },
        )
        if not rows:
            return None
        return to_kinship_record(rows[0])

    async def find_duplicate(
        self, viewer_clan_id: UUID, data: CreateKinship
    ) -> KinshipRecord | None:
        is_symmetric = data.type in SYMMETRIC_KINSHIP_TYPES
        rows = await run_aql(
            self._db,
            f"""
            FOR edge IN {ARANGO_COLLECTIONS.kinships}
                FILTER edge.type == @type
                FILTER (
                    edge._from == @person_a_doc_id AND edge._to == @person_b_doc_id
                ) OR (
                    @is_symmetric
                    AND edge._from == @person_b_doc_id
                    AND edge._to == @person_a_doc_id
                )
                LIMIT 1
                RETURN edge
            """,
            bind_vars={
                "type": data.type,
                "person_a_doc_id": person_document_id(data.person_a_id),
                "person_b_doc_id": person_document_id(data.person_b_id),
                "is_symmetric": is_symmetric,
            },
        )
        if not rows:
            return None
        return to_kinship_record(rows[0])

    async def create(
        self, viewer_clan_id: UUID, data: CreateKinship
    ) -> KinshipRecord:
        kinship_id = new_uuid()
        timestamp = iso_now()
        await self._kinships.insert(
            {
                "_key": str(kinship_id),
                "_from": person_document_id(data.person_a_id),
                "_to": person_document_id(data.person_b_id),
                "type": data.type,
                "note": data.note,
                "event_year": data.event_year,
                "event_month": data.event_month,
                "event_day": data.event_day,
                "end_year": data.end_year,
                "end_month": data.end_month,
                "end_day": data.end_day,
                "is_active": data.is_active,
                "created_at": timestamp,
                "updated_at": timestamp,
            }
        )
        kinship = await self.get(kinship_id, viewer_clan_id)
        if kinship is None:
            raise ValueError(f"Kinship {kinship_id} not found after creation")
        return kinship

    async def update(
        self,
        kinship_id: UUID,
        viewer_clan_id: UUID,
        data: UpdateKinship,
    ) -> KinshipRecord:
        changes = {
            field_name: getattr(data, field_name)
            for field_name in data.fields_set
        }
        changes["_key"] = str(kinship_id)
        changes["updated_at"] = iso_now()
        await self._kinships.update(changes, keep_null=True)
        kinship = await self.get(kinship_id, viewer_clan_id)
        if kinship is None:
            raise ValueError(f"Kinship {kinship_id} not found after update")
        return kinship

    async def delete(self, kinship_id: UUID, viewer_clan_id: UUID) -> bool:
        if not await self.get(kinship_id, viewer_clan_id):
            return False
        await self._kinships.delete(str(kinship_id), ignore_missing=True)
        return True
