from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.core.models.custom_events import CreateCustomEvent, UpdateCustomEvent
from app.core.services import custom_events as custom_event_app
from app.entrypoints.api.dependencies import ClanEditorDep, ClanMemberDep, UnitOfWorkDep
from app.entrypoints.api.mappers import to_custom_event_response
from app.entrypoints.api.schemas.custom_event import (
    CustomEventCreate,
    CustomEventResponse,
    CustomEventUpdate,
)
from app.entrypoints.api.v1.params import DEFAULT_LIST_LIMIT, MAX_PAGE_LIMIT

router = APIRouter(tags=["Custom Events"])

CustomEventSkip = Annotated[int, Query(ge=0)]
CustomEventLimit = Annotated[int, Query(ge=1, le=MAX_PAGE_LIMIT)]


def _to_create_custom_event(data: CustomEventCreate) -> CreateCustomEvent:
    return CreateCustomEvent(
        title=data.title,
        description=data.description,
        event_type=data.event_type,
        event_year=data.event_year,
        event_month=data.event_month,
        event_day=data.event_day,
        is_recurring=data.is_recurring,
        person_ids=list(data.person_ids),
    )


def _to_update_custom_event(data: CustomEventUpdate) -> UpdateCustomEvent:
    return UpdateCustomEvent(
        title=data.title,
        description=data.description,
        event_type=data.event_type,
        event_year=data.event_year,
        event_month=data.event_month,
        event_day=data.event_day,
        is_recurring=data.is_recurring,
        person_ids=list(data.person_ids) if data.person_ids is not None else None,
        fields_set=set(data.model_fields_set),
    )


@router.get("", response_model=list[CustomEventResponse])
async def read_custom_events(
    uow: UnitOfWorkDep,
    cm: ClanMemberDep,
    skip: CustomEventSkip = 0,
    limit: CustomEventLimit = DEFAULT_LIST_LIMIT,
) -> list[CustomEventResponse]:
    events = await custom_event_app.list_custom_events(
        uow,
        cm.clan_id,
        skip=skip,
        limit=limit,
    )
    return [to_custom_event_response(event) for event in events]


@router.get("/{event_id}", response_model=CustomEventResponse)
async def read_custom_event(
    event_id: UUID,
    uow: UnitOfWorkDep,
    cm: ClanMemberDep,
) -> CustomEventResponse:
    event = await custom_event_app.get_custom_event(uow, event_id, cm.clan_id)
    return to_custom_event_response(event)


@router.post("", response_model=CustomEventResponse, status_code=status.HTTP_201_CREATED)
async def create_custom_event(
    event_in: CustomEventCreate,
    uow: UnitOfWorkDep,
    cm: ClanEditorDep,
) -> CustomEventResponse:
    event = await custom_event_app.create_custom_event(
        uow,
        clan_id=cm.clan_id,
        created_by=cm.user_id,
        data=_to_create_custom_event(event_in),
    )
    return to_custom_event_response(event)


@router.patch("/{event_id}", response_model=CustomEventResponse)
async def update_custom_event(
    event_id: UUID,
    event_in: CustomEventUpdate,
    uow: UnitOfWorkDep,
    cm: ClanEditorDep,
) -> CustomEventResponse:
    event = await custom_event_app.update_custom_event(
        uow,
        event_id=event_id,
        clan_id=cm.clan_id,
        data=_to_update_custom_event(event_in),
    )
    return to_custom_event_response(event)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_custom_event(
    event_id: UUID,
    uow: UnitOfWorkDep,
    cm: ClanEditorDep,
) -> None:
    await custom_event_app.delete_custom_event(uow, event_id, cm.clan_id)
