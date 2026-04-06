from uuid import UUID

from fastapi import APIRouter, status

from app.core.models.identity import UpdateUser
from app.core.services import auth as auth_app
from app.core.services import users as user_app
from app.entrypoints.api.dependencies import (
    CurrentUserDep,
    PasswordHasherDep,
    SystemAdminDep,
    UnitOfWorkDep,
)
from app.entrypoints.api.mappers import to_user_me_response, to_user_response
from app.entrypoints.api.schemas.user import (
    ManagedUserCreate,
    UserMeResponse,
    UserResponse,
    UserSelfUpdate,
)

router = APIRouter(tags=["Users"])


def _to_update_user(data: UserSelfUpdate) -> UpdateUser:
    return UpdateUser(
        phone_number=data.phone_number,
        full_name=data.full_name,
        avatar_url=data.avatar_url,
        fields_set=set(data.model_fields_set),
    )


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_in: ManagedUserCreate,
    uow: UnitOfWorkDep,
    password_hasher: PasswordHasherDep,
    system_admin: SystemAdminDep,
) -> UserResponse:
    initial_password = user_in.password or user_in.phone_number
    user = await auth_app.create_managed_user(
        uow,
        password_hasher,
        auth_app.CreateManagedUserInput(
            phone_number=user_in.phone_number,
            password=initial_password,
            full_name=user_in.full_name,
            avatar_url=user_in.avatar_url,
            is_active=user_in.is_active,
            must_change_password=user_in.must_change_password,
        ),
    )
    return to_user_response(user)


@router.get("/me", response_model=UserMeResponse)
async def read_user_me(
    uow: UnitOfWorkDep,
    current_user: CurrentUserDep,
) -> UserMeResponse:
    profile = await user_app.get_user_profile(uow, current_user.id)
    return to_user_me_response(profile)


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    user_in: UserSelfUpdate,
    uow: UnitOfWorkDep,
    current_user: CurrentUserDep,
) -> UserResponse:
    user = await user_app.update_user_profile(
        uow,
        user_id=user_id,
        current_user_id=current_user.id,
        data=_to_update_user(user_in),
    )
    return to_user_response(user)


@router.patch("/{user_id}/status", response_model=UserResponse)
async def toggle_user_status(
    user_id: UUID,
    is_active: bool,
    uow: UnitOfWorkDep,
    current_user: CurrentUserDep,
) -> UserResponse:
    user = await user_app.toggle_user_status(
        uow,
        user_id=user_id,
        current_user_id=current_user.id,
        is_active=is_active,
    )
    return to_user_response(user)
