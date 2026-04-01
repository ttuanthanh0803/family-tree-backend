from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.security import OAuth2PasswordRequestForm

from crud import user_crud
from db.models.user import User
from schemas.user_schema import UserCreate, ChangePasswordRequest
from core.exceptions import (
    UserAlreadyExistsException,
    ForbiddenException,
    InvalidCredentialsException,
    InactiveUserException,
    AppException,
)
from core.security import verify_password, get_password_hash
from services.user_service import UserService


class AuthService:
    @staticmethod
    async def register(db: AsyncSession, user_in: UserCreate) -> User:
        user = await user_crud.get_user_by_phone(db, phone_number=user_in.phone_number)
        if user:
            raise UserAlreadyExistsException(
                "The user with this phone number already exists in the system."
            )

        user_count = await user_crud.count_users(db)
        is_first_user = user_count == 0

        if not is_first_user:
            raise ForbiddenException(
                "Public registration is disabled. Only the first user can register as an admin."
            )

        return await UserService.create_user(db, user_in=user_in, is_first_user=is_first_user)

    @staticmethod
    async def authenticate(db: AsyncSession, form_data: OAuth2PasswordRequestForm) -> User:
        user = await user_crud.get_user_by_phone(db, phone_number=form_data.username)
        if not user:
            raise InvalidCredentialsException()

        if not verify_password(form_data.password, user.hashed_password):
            raise InvalidCredentialsException()

        if not user.is_active:
            raise InactiveUserException()

        return user

    @staticmethod
    async def change_password(
        db: AsyncSession, current_user: User, payload: ChangePasswordRequest
    ) -> User:
        if not verify_password(payload.current_password, current_user.hashed_password):
            raise InvalidCredentialsException("Mật khẩu hiện tại không đúng")

        update_data = {
            "hashed_password": get_password_hash(payload.new_password),
            "must_change_password": False,
        }
        return await user_crud.update_user(db, user=current_user, update_data=update_data)
