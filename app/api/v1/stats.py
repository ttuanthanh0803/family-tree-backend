from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, require_clan_viewer
from app.models.clan_member import ClanMember
from app.schemas.stats import StatsResponse
from app.services import stats as stats_service

router = APIRouter(tags=["Stats"])


@router.get("", response_model=StatsResponse)
async def get_stats(
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_viewer),
) -> StatsResponse:
    return await stats_service.get_family_stats(db, cm.clan_id)
