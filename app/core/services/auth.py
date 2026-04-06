from dataclasses import dataclass
from uuid import UUID

from app.core.errors import (
    AuthenticationError,
    BadRequestError,
    ConflictError,
    InactiveUserError,
    NotFoundError,
)
from app.core.models.identity import (
    AuthResult,
    CreateUser,
    UpdateUser,
    UserRecord,
)
from app.core.ports.security import PasswordHasherPort, TokenServicePort
from app.core.ports.unit_of_work import UnitOfWorkPort


@dataclass(slots=True)
class RegisterUserInput:
    phone_number: str
    password: str
    full_name: str | None = None


@dataclass(slots=True)
class ChangePasswordInput:
    current_password: str
    new_password: str


@dataclass(slots=True)
class CreateManagedUserInput:
    phone_number: str
    password: str
    full_name: str | None = None
    avatar_url: str | None = None
    is_active: bool = True
    must_change_password: bool = True


def _normalize_required_text(value: str, field_name: str) -> str:
    normalized_value = value.strip()
    if not normalized_value:
        raise BadRequestError(f"{field_name} must not be blank")
    return normalized_value


def _normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None

    normalized_value = value.strip()
    return normalized_value or None


async def _ensure_phone_number_available(
    uow: UnitOfWorkPort, phone_number: str
) -> None:
    existing_user = await uow.users.get_by_phone(phone_number)
    if existing_user:
        raise BadRequestError(
            "The user with this phone number already exists in the system."
        )


async def _create_user(
    uow: UnitOfWorkPort,
    password_hasher: PasswordHasherPort,
    data: CreateManagedUserInput,
    *,
    is_system_admin: bool,
) -> UserRecord:
    normalized_phone_number = _normalize_required_text(
        data.phone_number, "phone number"
    )
    normalized_full_name = _normalize_optional_text(data.full_name)
    normalized_avatar_url = _normalize_optional_text(data.avatar_url)

    await _ensure_phone_number_available(uow, normalized_phone_number)
    if is_system_admin and await uow.users.get_system_admin():
        raise ConflictError("A system admin already exists in the system.")

    user = await uow.users.create(
        CreateUser(
            phone_number=normalized_phone_number,
            hashed_password=password_hasher.hash_password(data.password),
            full_name=normalized_full_name,
            avatar_url=normalized_avatar_url,
            is_active=data.is_active,
            must_change_password=data.must_change_password,
            is_system_admin=is_system_admin,
        )
    )
    await uow.commit()
    return user


async def register_user(
    uow: UnitOfWorkPort, password_hasher: PasswordHasherPort, data: RegisterUserInput
) -> UserRecord:
    return await _create_user(
        uow,
        password_hasher,
        CreateManagedUserInput(
            phone_number=data.phone_number,
            password=data.password,
            full_name=data.full_name,
            must_change_password=False,
        ),
        is_system_admin=False,
    )


async def create_managed_user(
    uow: UnitOfWorkPort,
    password_hasher: PasswordHasherPort,
    data: CreateManagedUserInput,
) -> UserRecord:
    return await _create_user(
        uow,
        password_hasher,
        data,
        is_system_admin=False,
    )


async def create_system_admin(
    uow: UnitOfWorkPort,
    password_hasher: PasswordHasherPort,
    data: CreateManagedUserInput,
) -> UserRecord:
    return await _create_user(
        uow,
        password_hasher,
        data,
        is_system_admin=True,
    )


async def authenticate_user(
    uow: UnitOfWorkPort,
    password_hasher: PasswordHasherPort,
    *,
    phone_number: str,
    password: str,
) -> UserRecord:
    user = await uow.users.get_by_phone(phone_number.strip())
    if not user or not password_hasher.verify_password(password, user.hashed_password):
        raise AuthenticationError("Incorrect phone number or password")
    if not user.is_active:
        raise InactiveUserError()
    return user


async def login_user(
    uow: UnitOfWorkPort,
    password_hasher: PasswordHasherPort,
    token_service: TokenServicePort,
    *,
    phone_number: str,
    password: str,
) -> AuthResult:
    user = await authenticate_user(
        uow,
        password_hasher,
        phone_number=phone_number,
        password=password,
    )
    return AuthResult(
        access_token=token_service.create_access_token(str(user.id)),
        token_type="bearer",
        must_change_password=user.must_change_password,
    )


async def change_password(
    uow: UnitOfWorkPort,
    password_hasher: PasswordHasherPort,
    *,
    current_user_id: UUID,
    data: ChangePasswordInput,
) -> UserRecord:
    current_user = await uow.users.get(current_user_id)
    if not current_user:
        raise NotFoundError("User not found")
    if not password_hasher.verify_password(
        data.current_password, current_user.hashed_password
    ):
        raise AuthenticationError("Mật khẩu hiện tại không đúng")

    updated_user = await uow.users.update(
        current_user.id,
        UpdateUser(
            hashed_password=password_hasher.hash_password(data.new_password),
            must_change_password=False,
            fields_set={"hashed_password", "must_change_password"},
        ),
    )
    await uow.commit()
    return updated_user


async def resolve_current_user(
    uow: UnitOfWorkPort, token_service: TokenServicePort, token: str
) -> UserRecord:
    subject = token_service.decode_subject(token)
    if subject is None:
        raise AuthenticationError("Could not validate credentials")

    try:
        user_id = UUID(subject)
    except ValueError as exc:
        raise AuthenticationError("Could not validate credentials") from exc

    user = await uow.users.get(user_id)
    if not user:
        raise NotFoundError("User not found")
    if not user.is_active:
        raise InactiveUserError()
    return user
