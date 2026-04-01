from uuid import UUID
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from schemas.member_schema import MemberCreate, MemberUpdate, MemberResponse
from services.member_service import MemberService

from core.deps import require_editor_or_admin, require_member
from db.models.user import User

router = APIRouter(prefix="/members", tags=["Members"])


@router.post("", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
async def create_member(
    member_in: MemberCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
) -> MemberResponse:
    return await MemberService.create_member(db, member_in)


@router.get("", response_model=list[MemberResponse])
async def read_members(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_member),
) -> list[MemberResponse]:
    return await MemberService.get_members(db, skip=skip, limit=limit)


@router.get("/{member_id}", response_model=MemberResponse)
async def read_member(
    member_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_member),
) -> MemberResponse:
    return await MemberService.get_member(db, member_id)


@router.patch("/{member_id}", response_model=MemberResponse)
async def update_member(
    member_id: UUID,
    member_in: MemberUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
) -> MemberResponse:
    return await MemberService.update_member(db, member_id, member_in)


@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_member(
    member_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
) -> None:
    await MemberService.delete_member(db, member_id)
