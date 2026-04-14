from __future__ import annotations

from datetime import date
from uuid import UUID

from arangoasync.database import StandardDatabase

from app.adapters.repository.arango_common import (
    clan_document_id,
    person_document_id,
    run_aql,
    to_affiliation_record,
    to_kinship_record,
    to_person_record,
)
from app.core.models.graphs import (
    EventPersonRecord,
    FamilyEventsSummary,
    GenerationStatRecord,
    GraphSnapshot,
    StatsSummary,
)
from app.core.ports.graph_queries import GraphQueryPort
from app.infrastructure.arango import ARANGO_COLLECTIONS

CHILD_EDGE_TYPES = ["parent", "adopted_child", "biological_child"]
SPOUSE_EDGE_TYPES = ["spouse", "marriage"]
_VALID_TRAVERSAL_DIRECTIONS = frozenset({"INBOUND", "OUTBOUND", "ANY"})


class ArangoGraphQueryRepository(GraphQueryPort):
    def __init__(self, db: StandardDatabase):
        self._db = db

    async def _fetch_affiliations(self, person_keys: list[str]) -> dict[str, list[dict]]:
        if not person_keys:
            return {}
        rows = await run_aql(
            self._db,
            f"""
            FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                FILTER PARSE_IDENTIFIER(edge._from).key IN @person_keys
                RETURN {{
                    person_key: PARSE_IDENTIFIER(edge._from).key,
                    clan_id: PARSE_IDENTIFIER(edge._to).key,
                    kind: edge.kind,
                    is_primary: edge.is_primary
                }}
            """,
            bind_vars={"person_keys": person_keys},
        )
        result = {person_key: [] for person_key in person_keys}
        for row in rows:
            result[row["person_key"]].append(row)
        return result

    async def _hydrate_snapshot(
        self,
        *,
        root_person_id: UUID,
        viewer_clan_id: UUID,
        person_keys: list[str],
    ) -> GraphSnapshot:
        if not person_keys:
            return GraphSnapshot(root_person_id=root_person_id)
        docs = await run_aql(
            self._db,
            f"""
            FOR key IN @person_keys
                LET doc = DOCUMENT(CONCAT("{ARANGO_COLLECTIONS.persons}/", key))
                FILTER doc != null
                RETURN doc
            """,
            bind_vars={"person_keys": person_keys},
        )
        aff_map = await self._fetch_affiliations(person_keys)
        kinships = await run_aql(
            self._db,
            f"""
            FOR edge IN {ARANGO_COLLECTIONS.kinships}
                FILTER PARSE_IDENTIFIER(edge._from).key IN @person_keys
                FILTER PARSE_IDENTIFIER(edge._to).key IN @person_keys
                RETURN edge
            """,
            bind_vars={"person_keys": person_keys},
        )
        return GraphSnapshot(
            root_person_id=root_person_id,
            persons=[
                to_person_record(
                    doc,
                    affiliations=[
                        to_affiliation_record(item)
                        for item in aff_map.get(doc["_key"], [])
                    ],
                    viewer_clan_id=viewer_clan_id,
                )
                for doc in docs
            ],
            kinships=[to_kinship_record(edge) for edge in kinships],
        )

    async def can_view_person(self, person_id: UUID, viewer_clan_id: UUID) -> bool:
        rows = await run_aql(
            self._db,
            f"""
            LET target = @target_person_doc_id
            LET viewerClan = @viewer_clan_doc_id
            LET directAccess = LENGTH(
                FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                    FILTER edge._from == target AND edge._to == viewerClan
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

    async def _get_person_keys(
        self,
        *,
        root_person_id: UUID,
        traversal_direction: str,
        max_depth: int,
        include_spouses: bool,
    ) -> list[str]:
        if traversal_direction not in _VALID_TRAVERSAL_DIRECTIONS:
            raise ValueError(f"Invalid traversal direction: {traversal_direction}")
        rows = await run_aql(
            self._db,
            f"""
            LET root = @root_person_doc_id
            LET traversedIds = (
                FOR vertex, edge, path IN 1..@max_depth {traversal_direction} root {ARANGO_COLLECTIONS.kinships}
                    PRUNE edge.type IN @spouse_edge_types
                    OPTIONS {{ bfs: true, uniqueVertices: "path" }}
                    FILTER edge.type IN @child_edge_types
                    RETURN vertex._id
            )
            LET baseIds = UNIQUE(APPEND([root], traversedIds))
            LET baseSpouseIds = (
                @include_spouses
                    ? (
                        FOR edge IN {ARANGO_COLLECTIONS.kinships}
                            FILTER edge.type IN @spouse_edge_types
                            FILTER edge._from IN baseIds OR edge._to IN baseIds
                            RETURN edge._from IN baseIds ? edge._to : edge._from
                    )
                    : []
            )
            LET spouseChildIds = (
                @include_spouses
                    ? FLATTEN(
                        FOR spouseId IN baseSpouseIds
                            RETURN (
                                FOR v2, e2 IN 1..@max_depth {traversal_direction} spouseId {ARANGO_COLLECTIONS.kinships}
                                    PRUNE e2.type IN @spouse_edge_types
                                    OPTIONS {{ bfs: true, uniqueVertices: "path" }}
                                    FILTER e2.type IN @child_edge_types
                                    RETURN v2._id
                            )
                    )
                    : []
            )
            LET allDescendantIds = UNIQUE(APPEND(APPEND(baseIds, baseSpouseIds), spouseChildIds))
            LET allSpouseIds = (
                @include_spouses
                    ? (
                        FOR edge IN {ARANGO_COLLECTIONS.kinships}
                            FILTER edge.type IN @spouse_edge_types
                            FILTER edge._from IN allDescendantIds OR edge._to IN allDescendantIds
                            RETURN edge._from IN allDescendantIds ? edge._to : edge._from
                    )
                    : []
            )
            LET allIds = UNIQUE(APPEND(allDescendantIds, allSpouseIds))
            LET allKeys = (
                FOR id IN allIds
                    RETURN PARSE_IDENTIFIER(id).key
            )
            RETURN allKeys
            """,
            bind_vars={
                "root_person_doc_id": person_document_id(root_person_id),
                "max_depth": max_depth,
                "include_spouses": include_spouses,
                "child_edge_types": CHILD_EDGE_TYPES,
                "spouse_edge_types": SPOUSE_EDGE_TYPES,
            },
        )
        return rows[0] if rows else []

    async def _find_root_ancestor_key(self, person_keys: list[str]) -> str | None:
        if not person_keys:
            return None
        rows = await run_aql(
            self._db,
            f"""
            LET personIds = (
                FOR key IN @person_keys
                    RETURN CONCAT("{ARANGO_COLLECTIONS.persons}/", key)
            )
            LET parentIds = (
                FOR edge IN {ARANGO_COLLECTIONS.kinships}
                    FILTER edge.type IN @child_edge_types
                    FILTER edge._from IN personIds
                    FILTER edge._to IN personIds
                    RETURN edge._from
            )
            LET childIds = (
                FOR edge IN {ARANGO_COLLECTIONS.kinships}
                    FILTER edge.type IN @child_edge_types
                    FILTER edge._from IN personIds
                    FILTER edge._to IN personIds
                    RETURN edge._to
            )
            LET rootIds = MINUS(parentIds, childIds)
            LET roots = LENGTH(rootIds) > 0 ? rootIds : personIds
            FOR rootId IN roots
                LET doc = DOCUMENT(rootId)
                FILTER doc != null
                SORT doc.generation ASC, doc.birth_year ASC
                LIMIT 1
                RETURN PARSE_IDENTIFIER(rootId).key
            """,
            bind_vars={
                "person_keys": person_keys,
                "child_edge_types": CHILD_EDGE_TYPES,
            },
        )
        return rows[0] if rows else person_keys[0]

    async def get_clan_tree(self, clan_id: UUID) -> GraphSnapshot | None:
        clan_doc_id = clan_document_id(clan_id)
        person_keys = await run_aql(
            self._db,
            f"""
            FOR edge IN {ARANGO_COLLECTIONS.affiliations}
                FILTER edge._to == @clan_doc_id
                LET doc = DOCUMENT(edge._from)
                FILTER doc != null
                RETURN PARSE_IDENTIFIER(edge._from).key
            """,
            bind_vars={"clan_doc_id": clan_doc_id},
        )
        if not person_keys:
            return None
        root_key = await self._find_root_ancestor_key(person_keys)
        return await self._hydrate_snapshot(
            root_person_id=UUID(root_key) if root_key else UUID(person_keys[0]),
            viewer_clan_id=clan_id,
            person_keys=person_keys,
        )

    async def _get_parent_keys(self, person_id: UUID) -> list[str]:
        rows = await run_aql(
            self._db,
            f"""
            LET root = @root_person_doc_id
            FOR v, e IN 1..1 INBOUND root {ARANGO_COLLECTIONS.kinships}
                FILTER e.type IN @child_edge_types
                RETURN DISTINCT PARSE_IDENTIFIER(v._id).key
            """,
            bind_vars={
                "root_person_doc_id": person_document_id(person_id),
                "child_edge_types": CHILD_EDGE_TYPES,
            },
        )
        return rows

    async def get_family_view(
        self,
        person_id: UUID,
        viewer_clan_id: UUID,
        ancestor_depth: int,
        descendant_depth: int,
    ) -> GraphSnapshot | None:
        if not await self.can_view_person(person_id, viewer_clan_id):
            return None
        ancestor_keys = await self._get_person_keys(
            root_person_id=person_id,
            traversal_direction="INBOUND",
            max_depth=ancestor_depth,
            include_spouses=True,
        )
        descendant_keys = await self._get_person_keys(
            root_person_id=person_id,
            traversal_direction="OUTBOUND",
            max_depth=descendant_depth,
            include_spouses=True,
        )
        parent_keys = await self._get_parent_keys(person_id)
        sibling_tree_keys: set[str] = set()
        for parent_key in parent_keys:
            keys = await self._get_person_keys(
                root_person_id=UUID(parent_key),
                traversal_direction="OUTBOUND",
                max_depth=descendant_depth,
                include_spouses=True,
            )
            sibling_tree_keys.update(keys)
        merged_keys = list(
            set(ancestor_keys) | set(descendant_keys) | sibling_tree_keys
        )
        if not merged_keys:
            return GraphSnapshot(root_person_id=person_id)
        root_key = await self._find_root_ancestor_key(merged_keys)
        return await self._hydrate_snapshot(
            root_person_id=UUID(root_key) if root_key else person_id,
            viewer_clan_id=viewer_clan_id,
            person_keys=merged_keys,
        )

    async def get_lineage(
        self, root_person_id: UUID, viewer_clan_id: UUID
    ) -> GraphSnapshot | None:
        if not await self.can_view_person(root_person_id, viewer_clan_id):
            return None
        person_keys = await self._get_person_keys(
            root_person_id=root_person_id,
            traversal_direction="OUTBOUND",
            max_depth=4,
            include_spouses=True,
        )
        return await self._hydrate_snapshot(
            root_person_id=root_person_id,
            viewer_clan_id=viewer_clan_id,
            person_keys=person_keys,
        )

    async def get_ancestors(
        self, root_person_id: UUID, viewer_clan_id: UUID, max_depth: int
    ) -> GraphSnapshot | None:
        if not await self.can_view_person(root_person_id, viewer_clan_id):
            return None
        person_keys = await self._get_person_keys(
            root_person_id=root_person_id,
            traversal_direction="INBOUND",
            max_depth=max_depth,
            include_spouses=True,
        )
        return await self._hydrate_snapshot(
            root_person_id=root_person_id,
            viewer_clan_id=viewer_clan_id,
            person_keys=person_keys,
        )

    async def get_network(
        self, root_person_id: UUID, viewer_clan_id: UUID, max_depth: int
    ) -> GraphSnapshot | None:
        if not await self.can_view_person(root_person_id, viewer_clan_id):
            return None
        rows = await run_aql(
            self._db,
            f"""
            LET root = @root_person_doc_id
            LET personKeys = UNIQUE(
                APPEND(
                    [PARSE_IDENTIFIER(root).key],
                    (
                        FOR vertex, edge, path IN 1..@max_depth ANY root {ARANGO_COLLECTIONS.kinships}
                            OPTIONS {{ bfs: true, uniqueVertices: "global" }}
                            RETURN PARSE_IDENTIFIER(vertex._id).key
                    )
                )
            )
            RETURN personKeys
            """,
            bind_vars={
                "root_person_doc_id": person_document_id(root_person_id),
                "max_depth": max_depth,
            },
        )
        person_keys = rows[0] if rows else []
        return await self._hydrate_snapshot(
            root_person_id=root_person_id,
            viewer_clan_id=viewer_clan_id,
            person_keys=person_keys,
        )

    async def get_stats(self, clan_id: UUID) -> StatsSummary:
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

        person_ids = {p["_id"] for p in people}

        in_law_ids: set[str] = set()
        explicit_in_law_ids = {
            p["_id"] for p in people if p.get("is_in_law")
        }
        if person_ids:
            marriage_edges = await run_aql(
                self._db,
                f"""
                FOR edge IN {ARANGO_COLLECTIONS.kinships}
                    FILTER edge.type IN ["marriage", "spouse"]
                    FILTER edge._from IN @person_ids OR edge._to IN @person_ids
                    RETURN edge
                """,
                bind_vars={"person_ids": list(person_ids)},
            )
            child_edges = await run_aql(
                self._db,
                f"""
                FOR edge IN {ARANGO_COLLECTIONS.kinships}
                    FILTER edge.type IN ["biological_child", "adopted_child", "parent"]
                    FILTER edge._from IN @person_ids OR edge._to IN @person_ids
                    RETURN edge
                """,
                bind_vars={"person_ids": list(person_ids)},
            )

            parents: set[str] = set()
            for e in child_edges:
                parents.add(e["_from"])

            for e in marriage_edges:
                a, b = e["_from"], e["_to"]
                if a in parents and b not in parents and b in person_ids:
                    in_law_ids.add(b)
                elif b in parents and a not in parents and a in person_ids:
                    in_law_ids.add(a)

        all_in_law_ids = in_law_ids | explicit_in_law_ids

        total = len(people)
        male = sum(1 for p in people if p.get("gender") == "male")
        female = sum(1 for p in people if p.get("gender") == "female")
        deceased = sum(1 for p in people if p.get("is_deceased"))
        daughters_in_law = sum(
            1 for p in people
            if p["_id"] in all_in_law_ids and p.get("gender") == "female"
        )
        sons_in_law = sum(
            1 for p in people
            if p["_id"] in all_in_law_ids and p.get("gender") == "male"
        )
        first_born = sum(1 for p in people if p.get("birth_order") == 1)

        gen_counts: dict[int, int] = {}
        for p in people:
            gen = p.get("generation")
            if gen is not None:
                gen_counts[gen] = gen_counts.get(gen, 0) + 1

        return StatsSummary(
            total=total,
            male=male,
            female=female,
            other=total - male - female,
            deceased=deceased,
            living=total - deceased,
            daughters_in_law=daughters_in_law,
            sons_in_law=sons_in_law,
            first_born=first_born,
            generation_breakdown=[
                GenerationStatRecord(gen=gen, count=count)
                for gen, count in sorted(gen_counts.items())
            ],
        )

    async def get_events(self, clan_id: UUID, today: date) -> FamilyEventsSummary:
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

        def _days_until(month: int | None, day: int | None) -> int:
            if month is None or day is None:
                return 10_000
            try:
                target = date(today.year, month, day)
            except ValueError:
                return 10_000
            if target < today:
                try:
                    target = date(today.year + 1, month, day)
                except ValueError:
                    return 10_000
            return (target - today).days

        birthdays = sorted(
            [
                EventPersonRecord(
                    id=UUID(person["_key"]),
                    full_name=person["full_name"],
                    birth_year=person.get("birth_year"),
                    birth_month=person.get("birth_month"),
                    birth_day=person.get("birth_day"),
                    death_year=person.get("death_year"),
                    death_month=person.get("death_month"),
                    death_day=person.get("death_day"),
                    death_month_lunar=person.get("death_month_lunar"),
                    death_day_lunar=person.get("death_day_lunar"),
                    is_deceased=bool(person.get("is_deceased", False)),
                )
                for person in people
                if person.get("birth_month") and person.get("birth_day")
            ],
            key=lambda person: _days_until(person.birth_month, person.birth_day),
        )[:10]

        death_anniversaries = sorted(
            [
                EventPersonRecord(
                    id=UUID(person["_key"]),
                    full_name=person["full_name"],
                    birth_year=person.get("birth_year"),
                    birth_month=person.get("birth_month"),
                    birth_day=person.get("birth_day"),
                    death_year=person.get("death_year"),
                    death_month=person.get("death_month"),
                    death_day=person.get("death_day"),
                    death_month_lunar=person.get("death_month_lunar"),
                    death_day_lunar=person.get("death_day_lunar"),
                    is_deceased=bool(person.get("is_deceased", False)),
                )
                for person in people
                if person.get("death_month") and person.get("death_day")
            ],
            key=lambda person: _days_until(person.death_month, person.death_day),
        )[:10]

        return FamilyEventsSummary(
            upcoming_birthdays=birthdays,
            upcoming_death_anniversaries=death_anniversaries,
        )
