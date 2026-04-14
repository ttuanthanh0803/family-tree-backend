from fastapi import APIRouter

from app.core.services import graphs as graph_app
from app.entrypoints.api.dependencies import ClanMemberDep, UnitOfWorkDep
from app.entrypoints.api.mappers import to_stats_response
from app.entrypoints.api.schemas.stats import StatsResponse

router = APIRouter(tags=["Stats"])


@router.get("", response_model=StatsResponse)
async def get_stats(
    uow: UnitOfWorkDep,
    cm: ClanMemberDep,
) -> StatsResponse:
    stats = await graph_app.get_family_stats(uow, cm.clan_id)
    return to_stats_response(stats)
