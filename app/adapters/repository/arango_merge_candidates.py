from __future__ import annotations

from uuid import UUID

from arangoasync.database import StandardDatabase

from app.adapters.repository.arango_common import (
    iso_now,
    new_uuid,
    parse_datetime,
    person_document_id,
    run_aql,
)
from app.core.models.merge_candidates import (
    ApproveMergeCandidate,
    CreateMergeCandidate,
    MergeCandidateRecord,
    RejectMergeCandidate,
)
from app.core.ports.merge_review import MergeReviewPort
from app.infrastructure.arango import ARANGO_COLLECTIONS


def _to_merge_candidate_record(doc: dict) -> MergeCandidateRecord:
    return MergeCandidateRecord(
        id=UUID(doc["_key"]),
        person_ids=[UUID(person_id) for person_id in doc.get("person_ids", [])],
        reasons=list(doc.get("reasons", [])),
        status=doc["status"],
        auto_merge_safe=bool(doc.get("auto_merge_safe", False)),
        created_at=parse_datetime(doc.get("created_at")),
        reviewed_at=parse_datetime(doc["reviewed_at"]) if doc.get("reviewed_at") else None,
        reviewed_by=UUID(doc["reviewed_by"]) if doc.get("reviewed_by") else None,
        note=doc.get("note"),
    )


class ArangoMergeReviewRepository(MergeReviewPort):
    def __init__(self, db: StandardDatabase):
        self._db = db
        self._collection = db.collection(ARANGO_COLLECTIONS.merge_candidates)
        self._aliases = db.collection(ARANGO_COLLECTIONS.aliases)

    async def list(
        self, *, skip: int = 0, limit: int = 100
    ) -> list[MergeCandidateRecord]:
        docs = await run_aql(
            self._db,
            f"""
            FOR doc IN {ARANGO_COLLECTIONS.merge_candidates}
                SORT doc.created_at DESC
                LIMIT @skip, @limit
                RETURN doc
            """,
            bind_vars={"skip": skip, "limit": limit},
        )
        return [_to_merge_candidate_record(doc) for doc in docs]

    async def get(self, candidate_id: UUID) -> MergeCandidateRecord | None:
        doc = await self._collection.get(str(candidate_id))
        return _to_merge_candidate_record(doc) if doc else None

    async def create(self, data: CreateMergeCandidate) -> MergeCandidateRecord:
        candidate_id = new_uuid()
        timestamp = iso_now()
        await self._collection.insert(
            {
                "_key": str(candidate_id),
                "person_ids": [str(person_id) for person_id in data.person_ids],
                "reasons": list(data.reasons),
                "status": "pending",
                "auto_merge_safe": data.auto_merge_safe,
                "note": data.note,
                "created_at": timestamp,
                "reviewed_at": None,
                "reviewed_by": None,
            }
        )
        candidate = await self.get(candidate_id)
        if candidate is None:
            raise ValueError(f"Merge candidate {candidate_id} not found after creation")
        return candidate

    async def approve(
        self,
        candidate_id: UUID,
        reviewed_by: UUID,
        data: ApproveMergeCandidate,
    ) -> MergeCandidateRecord:
        candidate = await self._collection.get(str(candidate_id))
        if not candidate:
            raise ValueError(f"Merge candidate {candidate_id} not found")

        canonical_key = str(data.canonical_person_id)
        person_ids = candidate.get("person_ids", [])
        if canonical_key not in person_ids:
            raise ValueError(
                "canonical_person_id must be one of the candidate's person_ids"
            )

        for merged_key in person_ids:
            if merged_key == canonical_key:
                continue

            await self._aliases.insert(
                {
                    "_key": merged_key,
                    "person_id": canonical_key,
                    "created_at": iso_now(),
                },
                overwrite=True,
            )
            # Also update any existing aliases that pointed to the merged person
            await run_aql(
                self._db,
                f"""
                FOR alias IN {ARANGO_COLLECTIONS.aliases}
                    FILTER alias.person_id == @merged_key
                    UPDATE alias WITH {{ person_id: @canonical_key }} IN {ARANGO_COLLECTIONS.aliases}
                """,
                bind_vars={
                    "merged_key": merged_key,
                    "canonical_key": canonical_key,
                },
            )

            merge_vars = {
                "merged_key": merged_key,
                "merged_doc_id": person_document_id(merged_key),
                "canonical_key": canonical_key,
                "canonical_doc_id": person_document_id(canonical_key),
                "timestamp": iso_now(),
            }

            await run_aql(
                self._db,
                f"""
                LET mergedDocId = @merged_doc_id
                LET canonicalDocId = @canonical_doc_id
                FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                    FILTER edge._from == mergedDocId
                    UPSERT {{ _key: CONCAT(@canonical_key, ":", PARSE_IDENTIFIER(edge._to).key) }}
                        INSERT {{
                            _key: CONCAT(@canonical_key, ":", PARSE_IDENTIFIER(edge._to).key),
                            _from: canonicalDocId,
                            _to: edge._to,
                            kind: edge.kind,
                            is_primary: edge.is_primary,
                            created_at: edge.created_at,
                            updated_at: @timestamp
                        }}
                        UPDATE {{
                            kind: edge.kind,
                            is_primary: OLD.is_primary OR edge.is_primary,
                            updated_at: @timestamp
                        }}
                    IN {ARANGO_COLLECTIONS.affiliations}
                """,
                bind_vars=merge_vars,
            )
            await run_aql(
                self._db,
                f"""
                FOR edge IN {ARANGO_COLLECTIONS.kinships}
                    FILTER edge._from == @merged_doc_id
                    UPDATE edge WITH {{ _from: @canonical_doc_id, updated_at: @timestamp }} IN {ARANGO_COLLECTIONS.kinships}
                """,
                bind_vars=merge_vars,
            )
            await run_aql(
                self._db,
                f"""
                FOR edge IN {ARANGO_COLLECTIONS.kinships}
                    FILTER edge._to == @merged_doc_id
                    UPDATE edge WITH {{ _to: @canonical_doc_id, updated_at: @timestamp }} IN {ARANGO_COLLECTIONS.kinships}
                """,
                bind_vars=merge_vars,
            )
            # Remove self-referencing kinship edges created by the merge
            await run_aql(
                self._db,
                f"""
                FOR edge IN {ARANGO_COLLECTIONS.kinships}
                    FILTER edge._from == @canonical_doc_id AND edge._to == @canonical_doc_id
                    REMOVE edge IN {ARANGO_COLLECTIONS.kinships}
                """,
                bind_vars=merge_vars,
            )
            await run_aql(
                self._db,
                f"""
                FOR event IN {ARANGO_COLLECTIONS.custom_events}
                    FILTER @merged_key IN event.person_ids
                    UPDATE event WITH {{
                        person_ids: UNIQUE(APPEND(REMOVE_VALUE(event.person_ids, @merged_key), [@canonical_key])),
                        updated_at: @timestamp
                    }} IN {ARANGO_COLLECTIONS.custom_events}
                """,
                bind_vars=merge_vars,
            )
            await run_aql(
                self._db,
                f"""
                FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                    FILTER edge._from == @merged_doc_id
                    REMOVE edge IN {ARANGO_COLLECTIONS.affiliations}
                """,
                bind_vars=merge_vars,
            )
            await run_aql(
                self._db,
                f"REMOVE @merged_key IN {ARANGO_COLLECTIONS.persons}",
                bind_vars=merge_vars,
            )

        await self._collection.update(
            {
                "_key": str(candidate_id),
                "status": "approved",
                "reviewed_by": str(reviewed_by),
                "reviewed_at": iso_now(),
                "note": data.note,
            },
            keep_null=True,
        )
        updated = await self.get(candidate_id)
        if updated is None:
            raise ValueError(f"Merge candidate {candidate_id} not found after approval")
        return updated

    async def reject(
        self,
        candidate_id: UUID,
        reviewed_by: UUID,
        data: RejectMergeCandidate,
    ) -> MergeCandidateRecord:
        await self._collection.update(
            {
                "_key": str(candidate_id),
                "status": "rejected",
                "reviewed_by": str(reviewed_by),
                "reviewed_at": iso_now(),
                "note": data.note,
            },
            keep_null=True,
        )
        updated = await self.get(candidate_id)
        if updated is None:
            raise ValueError(f"Merge candidate {candidate_id} not found after rejection")
        return updated
