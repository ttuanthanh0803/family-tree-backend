from __future__ import annotations

from dataclasses import dataclass

from arangoasync import ArangoClient
from arangoasync.auth import Auth
from arangoasync.database import StandardDatabase

from app.infrastructure.config import settings


@dataclass(frozen=True, slots=True)
class ArangoCollections:
    persons: str
    clan_refs: str
    kinships: str
    affiliations: str
    aliases: str
    merge_candidates: str
    custom_events: str


ARANGO_COLLECTIONS = ArangoCollections(
    persons=settings.ARANGO_PERSONS_COLLECTION,
    clan_refs=settings.ARANGO_CLAN_REFS_COLLECTION,
    kinships=settings.ARANGO_KINSHIPS_COLLECTION,
    affiliations=settings.ARANGO_AFFILIATIONS_COLLECTION,
    aliases=settings.ARANGO_ALIASES_COLLECTION,
    merge_candidates=settings.ARANGO_MERGE_CANDIDATES_COLLECTION,
    custom_events=settings.ARANGO_CUSTOM_EVENTS_COLLECTION,
)

_client: ArangoClient | None = None
_database: StandardDatabase | None = None


def _auth() -> Auth:
    return Auth(
        username=settings.ARANGO_USERNAME,
        password=settings.ARANGO_PASSWORD,
    )


async def _create_database_if_missing(client: ArangoClient) -> None:
    system_db = await client.db("_system", auth=_auth())
    if not await system_db.has_database(settings.ARANGO_DATABASE):
        await system_db.create_database(settings.ARANGO_DATABASE)


async def _create_collection_if_missing(
    db: StandardDatabase,
    name: str,
    *,
    edge: bool = False,
) -> None:
    if not await db.has_collection(name):
        await db.create_collection(name, col_type="edge" if edge else "document")


async def _ensure_collections(db: StandardDatabase) -> None:
    await _create_collection_if_missing(db, ARANGO_COLLECTIONS.persons)
    await _create_collection_if_missing(db, ARANGO_COLLECTIONS.clan_refs)
    await _create_collection_if_missing(db, ARANGO_COLLECTIONS.aliases)
    await _create_collection_if_missing(db, ARANGO_COLLECTIONS.merge_candidates)
    await _create_collection_if_missing(db, ARANGO_COLLECTIONS.custom_events)
    await _create_collection_if_missing(db, ARANGO_COLLECTIONS.kinships, edge=True)
    await _create_collection_if_missing(db, ARANGO_COLLECTIONS.affiliations, edge=True)


async def _ensure_graph(db: StandardDatabase) -> None:
    if not await db.has_graph(settings.ARANGO_GRAPH_NAME):
        graph = await db.create_graph(
            settings.ARANGO_GRAPH_NAME,
            edge_definitions=[
                {
                    "collection": ARANGO_COLLECTIONS.kinships,
                    "from": [ARANGO_COLLECTIONS.persons],
                    "to": [ARANGO_COLLECTIONS.persons],
                },
                {
                    "collection": ARANGO_COLLECTIONS.affiliations,
                    "from": [ARANGO_COLLECTIONS.persons],
                    "to": [ARANGO_COLLECTIONS.clan_refs],
                },
            ],
            orphan_collections=[
                ARANGO_COLLECTIONS.aliases,
                ARANGO_COLLECTIONS.merge_candidates,
                ARANGO_COLLECTIONS.custom_events,
            ],
        )
        return

    graph = db.graph(settings.ARANGO_GRAPH_NAME)
    if not await graph.has_vertex_collection(ARANGO_COLLECTIONS.persons):
        await graph.create_vertex_collection(ARANGO_COLLECTIONS.persons)
    if not await graph.has_vertex_collection(ARANGO_COLLECTIONS.clan_refs):
        await graph.create_vertex_collection(ARANGO_COLLECTIONS.clan_refs)
    if not await graph.has_edge_definition(ARANGO_COLLECTIONS.kinships):
        await graph.create_edge_definition(
            ARANGO_COLLECTIONS.kinships,
            [ARANGO_COLLECTIONS.persons],
            [ARANGO_COLLECTIONS.persons],
        )
    if not await graph.has_edge_definition(ARANGO_COLLECTIONS.affiliations):
        await graph.create_edge_definition(
            ARANGO_COLLECTIONS.affiliations,
            [ARANGO_COLLECTIONS.persons],
            [ARANGO_COLLECTIONS.clan_refs],
        )


async def bootstrap_arango() -> None:
    client = ArangoClient(hosts=settings.arango_hosts_list)
    try:
        await _create_database_if_missing(client)
        db = await client.db(settings.ARANGO_DATABASE, auth=_auth())
        await _ensure_collections(db)
        await _ensure_graph(db)
    finally:
        await client.close()


async def get_arango_db() -> StandardDatabase:
    global _client, _database

    if _database is not None:
        return _database

    if settings.ARANGO_BOOTSTRAP:
        await bootstrap_arango()

    _client = ArangoClient(hosts=settings.arango_hosts_list)
    _database = await _client.db(settings.ARANGO_DATABASE, auth=_auth())
    return _database


async def close_arango() -> None:
    global _client, _database

    _database = None
    if _client is not None:
        await _client.close()
        _client = None
