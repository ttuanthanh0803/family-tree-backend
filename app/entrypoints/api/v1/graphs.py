from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.core.services import graphs as graph_app
from app.entrypoints.api.dependencies import ClockDep, QueryClanMemberDep, UnitOfWorkDep
from app.entrypoints.api.mappers import (
    to_events_response,
    to_graph_response,
    to_stats_response,
)
from app.entrypoints.api.schemas.events import EventsResponse
from app.entrypoints.api.schemas.graph import GraphResponse
from app.entrypoints.api.schemas.stats import StatsResponse

router = APIRouter(tags=["Graphs"])

DepthQuery = Annotated[int, Query(ge=1, le=10)]


@router.get("/clan-tree", response_model=GraphResponse)
async def read_clan_tree(
    uow: UnitOfWorkDep,
    cm: QueryClanMemberDep,
) -> GraphResponse:
    graph = await graph_app.get_clan_tree(uow, cm.clan_id)
    return to_graph_response(graph)


@router.get("/family", response_model=GraphResponse)
async def read_family_view(
    person_id: UUID,
    uow: UnitOfWorkDep,
    cm: QueryClanMemberDep,
    ancestor_depth: DepthQuery = 4,
    descendant_depth: DepthQuery = 4,
) -> GraphResponse:
    graph = await graph_app.get_family_view(
        uow,
        person_id,
        cm.clan_id,
        ancestor_depth,
        descendant_depth,
    )
    return to_graph_response(graph)


@router.get("/lineage", response_model=GraphResponse)
async def read_lineage(
    root_person_id: UUID,
    uow: UnitOfWorkDep,
    cm: QueryClanMemberDep,
) -> GraphResponse:
    graph = await graph_app.get_lineage(uow, root_person_id, cm.clan_id)
    return to_graph_response(graph)


@router.get("/ancestors", response_model=GraphResponse)
async def read_ancestors(
    root_person_id: UUID,
    uow: UnitOfWorkDep,
    cm: QueryClanMemberDep,
    max_depth: DepthQuery = 4,
) -> GraphResponse:
    graph = await graph_app.get_ancestors(
        uow,
        root_person_id,
        cm.clan_id,
        max_depth,
    )
    return to_graph_response(graph)


@router.get("/network", response_model=GraphResponse)
async def read_network(
    root_person_id: UUID,
    uow: UnitOfWorkDep,
    cm: QueryClanMemberDep,
    max_depth: DepthQuery = 2,
) -> GraphResponse:
    graph = await graph_app.get_network(
        uow,
        root_person_id,
        cm.clan_id,
        max_depth,
    )
    return to_graph_response(graph)


@router.get("/stats", response_model=StatsResponse)
async def read_graph_stats(
    uow: UnitOfWorkDep,
    cm: QueryClanMemberDep,
) -> StatsResponse:
    stats = await graph_app.get_family_stats(uow, cm.clan_id)
    return to_stats_response(stats)


@router.get("/events", response_model=EventsResponse)
async def read_graph_events(
    uow: UnitOfWorkDep,
    clock: ClockDep,
    cm: QueryClanMemberDep,
) -> EventsResponse:
    events = await graph_app.get_family_events(uow, clock, cm.clan_id)
    return to_events_response(events)
