from fastapi import APIRouter

from app.core.services import projections as projection_app
from app.entrypoints.api.dependencies import ClanViewerDep, ClockDep, UnitOfWorkDep
from app.entrypoints.api.mappers import to_events_response
from app.entrypoints.api.schemas.events import EventsResponse

router = APIRouter(tags=["Events"])


@router.get("", response_model=EventsResponse)
async def get_events(
    uow: UnitOfWorkDep,
    clock: ClockDep,
    cm: ClanViewerDep,
) -> EventsResponse:
    events = await projection_app.get_family_events(uow, clock, cm.clan_id)
    return to_events_response(events)
