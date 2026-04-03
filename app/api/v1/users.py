from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.repositories.clan_member import clan_member_repo
from app.schemas.user import ClanBrief, UserMeResponse, UserResponse, UserSelfUpdate
from app.services import user as user_service

router = APIRouter(tags=["Users"])


@router.get("/me", response_model=UserMeResponse)
async def read_user_me(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserMeResponse:
    memberships = await clan_member_repo.get_clans_of_user(db, current_user.id)
    clans = [
        ClanBrief(id=cm.clan.id, name=cm.clan.name, role=cm.role)
        for cm in memberships
    ]
    user_data = UserResponse.model_validate(current_user).model_dump()
    return UserMeResponse(**user_data, clans=clans)


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    user_in: UserSelfUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    return await user_service.update_user(db, user_id, user_in, current_user)


@router.patch("/{user_id}/status", response_model=UserResponse)
async def toggle_user_status(
    user_id: UUID,
    is_active: bool,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    return await user_service.toggle_user_status(db, user_id, is_active, current_user)
