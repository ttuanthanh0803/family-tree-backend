from uuid import UUID
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.deps import require_admin, get_current_user
from db.session import get_db
from schemas.user_schema import UserCreate, UserUpdate, UserResponse
from services.user_service import UserService
from db.models.user import User

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
async def read_user_me(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    return current_user


@router.get("", response_model=list[UserResponse])
async def read_users(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> list[UserResponse]:
    return await UserService.get_users(db, skip=skip, limit=limit)


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> UserResponse:
    return await UserService.create_user(db, user_in=user_in)


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    user_in: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> UserResponse:
    return await UserService.update_user(
        db, user_id=user_id, user_in=user_in, current_user=current_user
    )


@router.patch("/{user_id}/status", response_model=UserResponse)
async def toggle_user_status(
    user_id: UUID,
    is_active: bool,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> UserResponse:
    return await UserService.toggle_user_status(
        db, user_id=user_id, is_active=is_active, current_user=current_user
    )
