from fastapi import APIRouter

from app.core.services import graphs as graph_app
from app.entrypoints.api.dependencies import ClanMemberDep, ClockDep, UnitOfWorkDep
from app.entrypoints.api.mappers import to_events_response
from app.entrypoints.api.schemas.events import EventsResponse

router = APIRouter(tags=["Events"])


@router.get("", response_model=EventsResponse)
async def get_events(
    uow: UnitOfWorkDep,
    clock: ClockDep,
    cm: ClanMemberDep,
) -> EventsResponse:
    events = await graph_app.get_family_events(uow, clock, cm.clan_id)
    return to_events_response(events)
