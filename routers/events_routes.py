from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from db.session import get_db
from schemas.events_schema import EventsResponse
from services.events_service import EventsService
from core.deps import require_member
from db.models.user import User

router = APIRouter(prefix="/events", tags=["Events"])

@router.get("", response_model=EventsResponse)
async def get_events(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_member)
) -> EventsResponse:
    return await EventsService.get_family_events(db)
