from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.errors import ForbiddenError
from app.core.services import auth as auth_app
from app.entrypoints.api.dependencies import (
    CurrentUserDep,
    PasswordHasherDep,
    TokenServiceDep,
    UnitOfWorkDep,
)
from app.entrypoints.api.mappers import to_user_response
from app.entrypoints.api.schemas.token import Token
from app.entrypoints.api.schemas.user import (
    ChangePasswordRequest,
    UserCreate,
    UserResponse,
)
from app.infrastructure.config import settings

router = APIRouter(tags=["Auth"])
LoginForm = Annotated[OAuth2PasswordRequestForm, Depends()]


def _set_auth_cookie(response: Response, access_token: str) -> None:
    response.set_cookie(
        key=settings.AUTH_COOKIE_NAME,
        value=access_token,
        max_age=settings.auth_cookie_max_age_seconds,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        path=settings.AUTH_COOKIE_PATH,
        domain=settings.AUTH_COOKIE_DOMAIN,
    )


def _clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.AUTH_COOKIE_NAME,
        path=settings.AUTH_COOKIE_PATH,
        domain=settings.AUTH_COOKIE_DOMAIN,
    )


@router.post("/register", status_code=403)
async def register(
    user_in: UserCreate,
) -> None:
    raise ForbiddenError("Public registration is disabled")


@router.post("/login", response_model=Token)
async def login(
    uow: UnitOfWorkDep,
    password_hasher: PasswordHasherDep,
    token_service: TokenServiceDep,
    form_data: LoginForm,
    response: Response,
) -> Token:
    result = await auth_app.login_user(
        uow,
        password_hasher,
        token_service,
        phone_number=form_data.username,
        password=form_data.password,
    )
    _set_auth_cookie(response, result.access_token)
    return Token(
        access_token=result.access_token,
        token_type="bearer",
        must_change_password=result.must_change_password,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response) -> None:
    _clear_auth_cookie(response)


@router.post("/change-password", response_model=UserResponse)
async def change_password(
    payload: ChangePasswordRequest,
    uow: UnitOfWorkDep,
    password_hasher: PasswordHasherDep,
    current_user: CurrentUserDep,
) -> UserResponse:
    user = await auth_app.change_password(
        uow,
        password_hasher,
        current_user_id=current_user.id,
        data=auth_app.ChangePasswordInput(
            current_password=payload.current_password,
            new_password=payload.new_password,
        ),
    )
    return to_user_response(user)
