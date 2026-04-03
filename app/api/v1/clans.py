from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import (
    get_current_user,
    get_db,
    require_clan_admin,
    require_clan_owner,
    require_clan_viewer,
)
from app.models.clan_member import ClanMember
from app.models.user import User
from app.schemas.clan import ClanCreate, ClanResponse, ClanUpdate
from app.schemas.clan_member import (
    ClanMemberCreate,
    ClanMemberResponse,
    ClanMemberUpdate,
)
from app.services import clan as clan_service

router = APIRouter(tags=["Clans"])


@router.get("", response_model=list[ClanResponse])
async def list_clans(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ClanResponse]:
    return await clan_service.get_user_clans(db, current_user.id)


@router.post("", response_model=ClanResponse, status_code=status.HTTP_201_CREATED)
async def create_clan(
    clan_in: ClanCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ClanResponse:
    return await clan_service.create_clan(db, clan_in, created_by=current_user.id)


@router.get("/{clan_id}", response_model=ClanResponse)
async def read_clan(
    clan_id: UUID,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_viewer),
) -> ClanResponse:
    return await clan_service.get_clan(db, clan_id)


@router.patch("/{clan_id}", response_model=ClanResponse)
async def update_clan(
    clan_id: UUID,
    clan_in: ClanUpdate,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_admin),
) -> ClanResponse:
    return await clan_service.update_clan(db, clan_id, clan_in)


@router.delete("/{clan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_clan(
    clan_id: UUID,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_owner),
) -> None:
    await clan_service.delete_clan(db, clan_id)


# --- Clan membership management ---


@router.get("/{clan_id}/members-link", response_model=list[ClanMemberResponse])
async def list_clan_members(
    clan_id: UUID,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_viewer),
) -> list[ClanMemberResponse]:
    return await clan_service.get_clan_members(db, clan_id)


@router.post(
    "/{clan_id}/members-link",
    response_model=ClanMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_clan_member(
    clan_id: UUID,
    member_in: ClanMemberCreate,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_admin),
) -> ClanMemberResponse:
    return await clan_service.add_clan_member(
        db,
        clan_id,
        member_in.user_id,
        role=member_in.role,
        linked_member_id=member_in.linked_member_id,
    )


@router.patch("/{clan_id}/members-link/{user_id}", response_model=ClanMemberResponse)
async def update_clan_member(
    clan_id: UUID,
    user_id: UUID,
    member_in: ClanMemberUpdate,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_admin),
) -> ClanMemberResponse:
    return await clan_service.update_clan_member(
        db,
        clan_id,
        user_id,
        member_in,
    )


@router.delete(
    "/{clan_id}/members-link/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_clan_member(
    clan_id: UUID,
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_owner),
) -> None:
    await clan_service.remove_clan_member(db, clan_id, user_id)
