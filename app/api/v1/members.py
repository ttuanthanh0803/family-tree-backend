from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.params import DEFAULT_LIST_LIMIT, MAX_PAGE_LIMIT
from app.dependencies import get_db, require_clan_editor, require_clan_viewer
from app.models.clan_member import ClanMember
from app.schemas.member import MemberCreate, MemberResponse, MemberUpdate
from app.services import member as member_service

router = APIRouter(tags=["Members"])


@router.get("", response_model=list[MemberResponse])
async def read_members(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_LIST_LIMIT, ge=1, le=MAX_PAGE_LIMIT),
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_viewer),
) -> list[MemberResponse]:
    return await member_service.get_members(db, cm.clan_id, skip=skip, limit=limit)


@router.get("/{member_id}", response_model=MemberResponse)
async def read_member(
    member_id: UUID,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_viewer),
) -> MemberResponse:
    return await member_service.get_member(db, member_id, cm.clan_id)


@router.post("", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
async def create_member(
    member_in: MemberCreate,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_editor),
) -> MemberResponse:
    return await member_service.create_member(db, member_in, cm.clan_id)


@router.patch("/{member_id}", response_model=MemberResponse)
async def update_member(
    member_id: UUID,
    member_in: MemberUpdate,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_editor),
) -> MemberResponse:
    return await member_service.update_member(db, member_id, member_in, cm.clan_id)


@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_member(
    member_id: UUID,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_editor),
) -> None:
    await member_service.delete_member(db, member_id, cm.clan_id)
