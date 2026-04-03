from collections.abc import AsyncGenerator
from uuid import UUID

from fastapi import Depends, Path
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.exceptions import (
    ForbiddenException,
    InactiveUserException,
    InvalidCredentialsException,
    UserNotFoundException,
)
from app.models.clan_member import ClanMember
from app.models.user import User
from app.schemas.token import TokenPayload

engine = create_async_engine(
    settings.async_database_url,
    echo=settings.SQL_ECHO,
    future=True,
    pool_pre_ping=True,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_timeout=settings.DB_POOL_TIMEOUT,
    pool_recycle=settings.DB_POOL_RECYCLE,
)

async_session_maker = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
)

reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login"
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        yield session


async def get_current_user(
    db: AsyncSession = Depends(get_db),
    token: str = Depends(reusable_oauth2),
) -> User:
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        token_data = TokenPayload(**payload)
    except (JWTError, ValidationError):
        raise InvalidCredentialsException("Could not validate credentials")

    if token_data.sub is None:
        raise UserNotFoundException()

    from app.repositories.user import user_repo

    user = await user_repo.get(db, UUID(token_data.sub))
    if not user:
        raise UserNotFoundException()
    if not user.is_active:
        raise InactiveUserException()
    return user


async def get_current_clan_member(
    clan_id: UUID = Path(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ClanMember:
    from app.repositories.clan_member import clan_member_repo

    cm = await clan_member_repo.get_by_clan_and_user(db, clan_id, current_user.id)
    if not cm or not cm.is_active:
        raise ForbiddenException("You are not a member of this clan")
    return cm


def require_clan_role(allowed_roles: list[str]):
    async def role_checker(
        clan_member: ClanMember = Depends(get_current_clan_member),
    ) -> ClanMember:
        if clan_member.role not in allowed_roles:
            raise ForbiddenException("Insufficient permissions in this clan")
        return clan_member

    return role_checker


require_clan_owner = require_clan_role(["owner"])
require_clan_admin = require_clan_role(["owner", "admin"])
require_clan_editor = require_clan_role(["owner", "admin", "editor"])
require_clan_viewer = require_clan_role(["owner", "admin", "editor", "viewer"])
