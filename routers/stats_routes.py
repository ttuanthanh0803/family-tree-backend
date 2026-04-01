from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from db.session import get_db
from schemas.stats_schema import StatsResponse
from services.stats_service import StatsService
from core.deps import require_member
from db.models.user import User

router = APIRouter(prefix="/stats", tags=["Statistics"])

@router.get("", response_model=StatsResponse)
async def get_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_member)
) -> StatsResponse:
    return await StatsService.get_family_stats(db)
