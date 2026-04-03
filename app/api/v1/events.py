from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, require_clan_viewer
from app.models.clan_member import ClanMember
from app.schemas.events import EventsResponse
from app.services import events as events_service

router = APIRouter(tags=["Events"])


@router.get("", response_model=EventsResponse)
async def get_events(
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_viewer),
) -> EventsResponse:
    return await events_service.get_family_events(db, cm.clan_id)
