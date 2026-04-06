from fastapi import APIRouter

from app.core.services import projections as projection_app
from app.entrypoints.api.dependencies import ClanViewerDep, UnitOfWorkDep
from app.entrypoints.api.mappers import to_stats_response
from app.entrypoints.api.schemas.stats import StatsResponse

router = APIRouter(tags=["Stats"])


@router.get("", response_model=StatsResponse)
async def get_stats(
    uow: UnitOfWorkDep,
    cm: ClanViewerDep,
) -> StatsResponse:
    stats = await projection_app.get_family_stats(uow, cm.clan_id)
    return to_stats_response(stats)
