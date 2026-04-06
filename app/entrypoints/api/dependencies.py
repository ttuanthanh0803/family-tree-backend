from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, Path
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.clients.security import JwtTokenServiceAdapter, PasswordHasherAdapter
from app.adapters.clients.time import SystemClock
from app.adapters.repository.unit_of_work import SqlAlchemyUnitOfWork
from app.core.errors import AuthenticationError, ForbiddenError
from app.core.models.identity import ClanMembershipRecord, UserRecord
from app.core.ports.security import PasswordHasherPort, TokenServicePort
from app.core.ports.time import ClockPort
from app.core.ports.unit_of_work import UnitOfWorkPort
from app.core.services import auth as auth_app
from app.core.services import clans as clan_app
from app.infrastructure.config import settings
from app.infrastructure.database import get_db

reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login", auto_error=False
)

DbSession = Annotated[AsyncSession, Depends(get_db)]
BearerToken = Annotated[str | None, Depends(reusable_oauth2)]
ClanIdPath = Annotated[UUID, Path(...)]


def get_uow(db: DbSession) -> UnitOfWorkPort:
    return SqlAlchemyUnitOfWork(db)


def get_password_hasher() -> PasswordHasherPort:
    return PasswordHasherAdapter()


def get_token_service() -> TokenServicePort:
    return JwtTokenServiceAdapter()


def get_clock() -> ClockPort:
    return SystemClock()


UnitOfWorkDep = Annotated[UnitOfWorkPort, Depends(get_uow)]
PasswordHasherDep = Annotated[PasswordHasherPort, Depends(get_password_hasher)]
TokenServiceDep = Annotated[TokenServicePort, Depends(get_token_service)]
ClockDep = Annotated[ClockPort, Depends(get_clock)]


def get_request_token(
    bearer_token: BearerToken,
    auth_cookie: Annotated[
        str | None,
        Cookie(alias=settings.AUTH_COOKIE_NAME),
    ] = None,
) -> str:
    if bearer_token:
        return bearer_token
    if auth_cookie:
        return auth_cookie
    raise AuthenticationError("Could not validate credentials")


RequestTokenDep = Annotated[str, Depends(get_request_token)]


async def get_current_user(
    uow: UnitOfWorkDep,
    token: RequestTokenDep,
    token_service: TokenServiceDep,
) -> UserRecord:
    return await auth_app.resolve_current_user(uow, token_service, token)


CurrentUserDep = Annotated[UserRecord, Depends(get_current_user)]


async def require_system_admin(current_user: CurrentUserDep) -> UserRecord:
    if not current_user.is_system_admin:
        raise ForbiddenError("System admin permissions are required")
    return current_user


SystemAdminDep = Annotated[UserRecord, Depends(require_system_admin)]


async def get_current_clan_member(
    clan_id: ClanIdPath,
    current_user: CurrentUserDep,
    uow: UnitOfWorkDep,
) -> ClanMembershipRecord:
    return await clan_app.require_clan_role(
        uow,
        clan_id=clan_id,
        user_id=current_user.id,
        allowed_roles={"owner", "admin", "editor", "viewer"},
    )


CurrentClanMemberDep = Annotated[ClanMembershipRecord, Depends(get_current_clan_member)]


def require_clan_role(allowed_roles: list[str]):
    allowed_role_set = set(allowed_roles)

    async def role_checker(
        clan_id: ClanIdPath,
        current_user: CurrentUserDep,
        uow: UnitOfWorkDep,
    ) -> ClanMembershipRecord:
        return await clan_app.require_clan_role(
            uow,
            clan_id=clan_id,
            user_id=current_user.id,
            allowed_roles=allowed_role_set,
        )

    return role_checker


require_clan_owner = require_clan_role(["owner"])
require_clan_admin = require_clan_role(["owner", "admin"])
require_clan_editor = require_clan_role(["owner", "admin", "editor"])
require_clan_viewer = require_clan_role(["owner", "admin", "editor", "viewer"])

ClanOwnerDep = Annotated[ClanMembershipRecord, Depends(require_clan_owner)]
ClanAdminDep = Annotated[ClanMembershipRecord, Depends(require_clan_admin)]
ClanEditorDep = Annotated[ClanMembershipRecord, Depends(require_clan_editor)]
ClanViewerDep = Annotated[ClanMembershipRecord, Depends(require_clan_viewer)]
