from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, Path, Query
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.clients.cloudinary_storage import CloudinaryStorage
from app.adapters.clients.security import JwtTokenServiceAdapter, PasswordHasherAdapter
from app.adapters.clients.time import SystemClock
from app.adapters.repository.unit_of_work import SqlAlchemyUnitOfWork
from app.core.errors import AuthenticationError, ForbiddenError
from app.core.models.identity import ClanMembershipRecord, UserRecord
from app.core.models.roles import SystemRole
from app.core.ports.image_storage import ImageStoragePort
from app.core.ports.security import PasswordHasherPort, TokenServicePort
from app.core.ports.time import ClockPort
from app.core.ports.unit_of_work import UnitOfWorkPort
from app.core.services import auth as auth_app
from app.core.services import clans as clan_app
from app.infrastructure.arango import get_arango_db
from app.infrastructure.config import settings
from app.infrastructure.database import get_db

reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login", auto_error=False
)

DbSession = Annotated[AsyncSession, Depends(get_db)]
BearerToken = Annotated[str | None, Depends(reusable_oauth2)]
ClanIdPath = Annotated[UUID, Path(...)]
ClanIdQuery = Annotated[UUID, Query(..., alias="clan_id")]

async def get_uow(db: DbSession) -> UnitOfWorkPort:
    graph_db = await get_arango_db()
    return SqlAlchemyUnitOfWork(db, graph_db)


def get_password_hasher() -> PasswordHasherPort:
    return PasswordHasherAdapter()


def get_token_service() -> TokenServicePort:
    return JwtTokenServiceAdapter()


def get_clock() -> ClockPort:
    return SystemClock()


def get_image_storage() -> ImageStoragePort:
    return CloudinaryStorage()


UnitOfWorkDep = Annotated[UnitOfWorkPort, Depends(get_uow)]
PasswordHasherDep = Annotated[PasswordHasherPort, Depends(get_password_hasher)]
TokenServiceDep = Annotated[TokenServicePort, Depends(get_token_service)]
ClockDep = Annotated[ClockPort, Depends(get_clock)]
ImageStorageDep = Annotated[ImageStoragePort, Depends(get_image_storage)]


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
    if current_user.system_role != SystemRole.ADMIN:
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
        allowed_roles={"owner", "editor", "member"},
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
require_clan_editor = require_clan_role(["owner", "editor"])
require_clan_member = require_clan_role(["owner", "editor", "member"])

ClanOwnerDep = Annotated[ClanMembershipRecord, Depends(require_clan_owner)]
ClanEditorDep = Annotated[ClanMembershipRecord, Depends(require_clan_editor)]
ClanMemberDep = Annotated[ClanMembershipRecord, Depends(require_clan_member)]


async def get_current_query_clan_member(
    clan_id: ClanIdQuery,
    current_user: CurrentUserDep,
    uow: UnitOfWorkDep,
) -> ClanMembershipRecord:
    return await clan_app.require_clan_role(
        uow,
        clan_id=clan_id,
        user_id=current_user.id,
        allowed_roles={"owner", "editor", "member"},
    )


CurrentQueryClanMemberDep = Annotated[
    ClanMembershipRecord, Depends(get_current_query_clan_member)
]


def require_query_clan_role(allowed_roles: list[str]):
    allowed_role_set = set(allowed_roles)

    async def role_checker(
        clan_id: ClanIdQuery,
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


require_query_clan_owner = require_query_clan_role(["owner"])
require_query_clan_editor = require_query_clan_role(["owner", "editor"])
require_query_clan_member = require_query_clan_role(["owner", "editor", "member"])

QueryClanOwnerDep = Annotated[ClanMembershipRecord, Depends(require_query_clan_owner)]
QueryClanEditorDep = Annotated[ClanMembershipRecord, Depends(require_query_clan_editor)]
QueryClanMemberDep = Annotated[ClanMembershipRecord, Depends(require_query_clan_member)]
