from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.params import DEFAULT_LIST_LIMIT, MAX_PAGE_LIMIT
from app.dependencies import get_db, require_clan_editor, require_clan_viewer
from app.models.clan_member import ClanMember
from app.schemas.custom_event import (
    CustomEventCreate,
    CustomEventResponse,
    CustomEventUpdate,
)
from app.services import custom_event as custom_event_service

router = APIRouter(tags=["Custom Events"])


@router.get("", response_model=list[CustomEventResponse])
async def read_custom_events(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_LIST_LIMIT, ge=1, le=MAX_PAGE_LIMIT),
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_viewer),
) -> list[CustomEventResponse]:
    return await custom_event_service.get_custom_events(
        db, cm.clan_id, skip=skip, limit=limit
    )


@router.get("/{event_id}", response_model=CustomEventResponse)
async def read_custom_event(
    event_id: UUID,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_viewer),
) -> CustomEventResponse:
    return await custom_event_service.get_custom_event(db, event_id, cm.clan_id)


@router.post("", response_model=CustomEventResponse, status_code=status.HTTP_201_CREATED)
async def create_custom_event(
    event_in: CustomEventCreate,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_editor),
) -> CustomEventResponse:
    ev = await custom_event_service.create_custom_event(
        db, event_in, cm.clan_id, created_by=cm.user_id
    )
    return await custom_event_service.get_custom_event(db, ev.id, cm.clan_id)


@router.patch("/{event_id}", response_model=CustomEventResponse)
async def update_custom_event(
    event_id: UUID,
    event_in: CustomEventUpdate,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_editor),
) -> CustomEventResponse:
    await custom_event_service.update_custom_event(db, event_id, event_in, cm.clan_id)
    return await custom_event_service.get_custom_event(db, event_id, cm.clan_id)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_custom_event(
    event_id: UUID,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_editor),
) -> None:
    await custom_event_service.delete_custom_event(db, event_id, cm.clan_id)
