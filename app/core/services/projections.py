from datetime import date
from uuid import UUID

from app.core.errors import NotFoundError
from app.core.models.genealogy import FamilyEventsSummary, StatsSummary, TreeSnapshot
from app.core.ports.time import ClockPort
from app.core.ports.unit_of_work import UnitOfWorkPort


async def get_family_tree(
    uow: UnitOfWorkPort, root_id: UUID, clan_id: UUID
) -> TreeSnapshot:
    result = await uow.genealogy_reads.get_tree(root_id, clan_id)
    if not result:
        raise NotFoundError("Root member not found or no data")
    return result


async def get_ancestors_tree(
    uow: UnitOfWorkPort, root_id: UUID, clan_id: UUID, max_depth: int
) -> TreeSnapshot:
    result = await uow.genealogy_reads.get_ancestors(root_id, clan_id, max_depth)
    if not result:
        raise NotFoundError("Root member not found or no data")
    return result


async def get_family_network(
    uow: UnitOfWorkPort, root_id: UUID, clan_id: UUID, max_depth: int
) -> TreeSnapshot:
    result = await uow.genealogy_reads.get_network(root_id, clan_id, max_depth)
    if not result:
        raise NotFoundError("Root member not found or no data")
    return result


async def get_family_stats(uow: UnitOfWorkPort, clan_id: UUID) -> StatsSummary:
    return await uow.genealogy_reads.get_stats(clan_id)


async def get_family_events(
    uow: UnitOfWorkPort, clock: ClockPort, clan_id: UUID
) -> FamilyEventsSummary:
    today: date = clock.today()
    return await uow.genealogy_reads.get_events(clan_id, today)
