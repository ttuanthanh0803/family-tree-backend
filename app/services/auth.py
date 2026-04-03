from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_password_hash, verify_password
from app.exceptions import (
    InactiveUserException,
    InvalidCredentialsException,
    UserAlreadyExistsException,
)
from app.models.clan import Clan
from app.models.clan_member import ClanMember
from app.models.user import User
from app.repositories.user import user_repo
from app.schemas.user import UserCreate


async def register(db: AsyncSession, user_in: UserCreate) -> User:
    existing = await user_repo.get_by_phone(db, phone_number=user_in.phone_number)
    if existing:
        raise UserAlreadyExistsException(
            "The user with this phone number already exists in the system."
        )

    hashed = get_password_hash(user_in.password)
    user = User(
        phone_number=user_in.phone_number,
        hashed_password=hashed,
        full_name=user_in.full_name,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)

    clan = Clan(name=f"Gia tộc của {user.full_name or user.phone_number}", created_by=user.id)
    db.add(clan)
    await db.flush()
    await db.refresh(clan)

    cm = ClanMember(clan_id=clan.id, user_id=user.id, role="owner")
    db.add(cm)
    await db.flush()

    await db.commit()
    return user


async def authenticate(
    db: AsyncSession, form_data: OAuth2PasswordRequestForm
) -> User:
    user = await user_repo.get_by_phone(db, phone_number=form_data.username)
    if not user:
        raise InvalidCredentialsException()

    if not verify_password(form_data.password, user.hashed_password):
        raise InvalidCredentialsException()

    if not user.is_active:
        raise InactiveUserException()

    return user


async def change_password(
    db: AsyncSession, current_user: User, current_password: str, new_password: str
) -> User:
    if not verify_password(current_password, current_user.hashed_password):
        raise InvalidCredentialsException("Mật khẩu hiện tại không đúng")

    current_user.hashed_password = get_password_hash(new_password)
    current_user.must_change_password = False
    db.add(current_user)
    await db.flush()
    await db.refresh(current_user)
    await db.commit()
    return current_user
