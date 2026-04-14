from __future__ import annotations

from uuid import UUID

from app.core.errors import NotFoundError
from app.core.models.graphs import FamilyEventsSummary, GraphSnapshot, StatsSummary
from app.core.ports.time import ClockPort
from app.core.ports.unit_of_work import UnitOfWorkPort


async def get_lineage(
    uow: UnitOfWorkPort,
    root_person_id: UUID,
    clan_id: UUID,
) -> GraphSnapshot:
    result = await uow.graph_queries.get_lineage(root_person_id, clan_id)
    if not result:
        raise NotFoundError("Root person not found or no graph data")
    return result


async def get_ancestors(
    uow: UnitOfWorkPort,
    root_person_id: UUID,
    clan_id: UUID,
    max_depth: int,
) -> GraphSnapshot:
    result = await uow.graph_queries.get_ancestors(root_person_id, clan_id, max_depth)
    if not result:
        raise NotFoundError("Root person not found or no graph data")
    return result


async def get_network(
    uow: UnitOfWorkPort,
    root_person_id: UUID,
    clan_id: UUID,
    max_depth: int,
) -> GraphSnapshot:
    result = await uow.graph_queries.get_network(root_person_id, clan_id, max_depth)
    if not result:
        raise NotFoundError("Root person not found or no graph data")
    return result


async def get_clan_tree(
    uow: UnitOfWorkPort,
    clan_id: UUID,
) -> GraphSnapshot:
    result = await uow.graph_queries.get_clan_tree(clan_id)
    if not result:
        raise NotFoundError("No persons found in this clan")
    return result


async def get_family_view(
    uow: UnitOfWorkPort,
    person_id: UUID,
    clan_id: UUID,
    ancestor_depth: int,
    descendant_depth: int,
) -> GraphSnapshot:
    result = await uow.graph_queries.get_family_view(
        person_id, clan_id, ancestor_depth, descendant_depth
    )
    if not result:
        raise NotFoundError("Person not found or no graph data")
    return result


async def get_family_stats(uow: UnitOfWorkPort, clan_id: UUID) -> StatsSummary:
    return await uow.graph_queries.get_stats(clan_id)


async def get_family_events(
    uow: UnitOfWorkPort,
    clock: ClockPort,
    clan_id: UUID,
) -> FamilyEventsSummary:
    return await uow.graph_queries.get_events(clan_id, clock.today())
