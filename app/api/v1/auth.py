from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.token import Token
from app.schemas.user import ChangePasswordRequest, UserCreate, UserResponse
from app.services import auth as auth_service

router = APIRouter(tags=["Auth"])


@router.post("/register", response_model=UserResponse)
async def register(
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    return await auth_service.register(db, user_in)


@router.post("/login", response_model=Token)
async def login(
    db: AsyncSession = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends(),
) -> Token:
    user = await auth_service.authenticate(db, form_data)
    access_token = create_access_token(subject=str(user.id))
    return Token(
        access_token=access_token,
        token_type="bearer",
        must_change_password=user.must_change_password,
    )


@router.post("/change-password", response_model=UserResponse)
async def change_password(
    payload: ChangePasswordRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    return await auth_service.change_password(
        db, current_user, payload.current_password, payload.new_password
    )
