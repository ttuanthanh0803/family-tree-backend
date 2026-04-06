from uuid import UUID

from fastapi import APIRouter, status

from app.core.models.identity import (
    CreateClan,
    CreateClanMembership,
    UpdateClan,
    UpdateClanMembership,
)
from app.core.services import clans as clan_app
from app.entrypoints.api.dependencies import (
    ClanAdminDep,
    ClanOwnerDep,
    ClanViewerDep,
    CurrentUserDep,
    SystemAdminDep,
    UnitOfWorkDep,
)
from app.entrypoints.api.mappers import to_clan_membership_response, to_clan_response
from app.entrypoints.api.schemas.clan import (
    ClanCreate,
    ClanProvisionCreate,
    ClanResponse,
    ClanUpdate,
)
from app.entrypoints.api.schemas.clan_member import (
    ClanMemberCreate,
    ClanMemberResponse,
    ClanMemberUpdate,
)

router = APIRouter(tags=["Clans"])


def _to_create_clan(data: ClanCreate) -> CreateClan:
    return CreateClan(
        name=data.name,
        description=data.description,
        avatar_url=data.avatar_url,
    )


def _to_update_clan(data: ClanUpdate) -> UpdateClan:
    return UpdateClan(
        name=data.name,
        description=data.description,
        avatar_url=data.avatar_url,
        fields_set=set(data.model_fields_set),
    )


def _to_create_clan_membership(
    clan_id: UUID, data: ClanMemberCreate
) -> CreateClanMembership:
    return CreateClanMembership(
        clan_id=clan_id,
        user_id=data.user_id,
        role=data.role,
        linked_member_id=data.linked_member_id,
    )


def _to_update_clan_membership(data: ClanMemberUpdate) -> UpdateClanMembership:
    return UpdateClanMembership(
        role=data.role,
        linked_member_id=data.linked_member_id,
        is_active=data.is_active,
        fields_set=set(data.model_fields_set),
    )


@router.get("", response_model=list[ClanResponse])
async def list_clans(
    uow: UnitOfWorkDep,
    current_user: CurrentUserDep,
) -> list[ClanResponse]:
    clans = await clan_app.list_user_clans(uow, current_user.id)
    return [to_clan_response(clan) for clan in clans]


@router.post("", response_model=ClanResponse, status_code=status.HTTP_201_CREATED)
async def create_clan(
    clan_in: ClanProvisionCreate,
    uow: UnitOfWorkDep,
    system_admin: SystemAdminDep,
) -> ClanResponse:
    clan = await clan_app.create_clan(
        uow,
        created_by=system_admin.id,
        owner_user_id=clan_in.owner_user_id,
        data=ClanCreate(
            name=clan_in.name,
            description=clan_in.description,
            avatar_url=clan_in.avatar_url,
        ),
    )
    return to_clan_response(clan)


@router.get("/{clan_id}", response_model=ClanResponse)
async def read_clan(
    clan_id: UUID,
    uow: UnitOfWorkDep,
    cm: ClanViewerDep,
) -> ClanResponse:
    clan = await clan_app.get_clan(uow, clan_id)
    return to_clan_response(clan)


@router.patch("/{clan_id}", response_model=ClanResponse)
async def update_clan(
    clan_id: UUID,
    clan_in: ClanUpdate,
    uow: UnitOfWorkDep,
    cm: ClanAdminDep,
) -> ClanResponse:
    clan = await clan_app.update_clan(
        uow,
        clan_id=clan_id,
        data=_to_update_clan(clan_in),
    )
    return to_clan_response(clan)


@router.delete("/{clan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_clan(
    clan_id: UUID,
    uow: UnitOfWorkDep,
    cm: ClanOwnerDep,
) -> None:
    await clan_app.delete_clan(uow, clan_id)


@router.get("/{clan_id}/members-link", response_model=list[ClanMemberResponse])
async def list_clan_members(
    clan_id: UUID,
    uow: UnitOfWorkDep,
    cm: ClanViewerDep,
) -> list[ClanMemberResponse]:
    memberships = await clan_app.list_clan_members(uow, clan_id)
    return [to_clan_membership_response(item) for item in memberships]


@router.post(
    "/{clan_id}/members-link",
    response_model=ClanMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_clan_member(
    clan_id: UUID,
    member_in: ClanMemberCreate,
    uow: UnitOfWorkDep,
    cm: ClanAdminDep,
) -> ClanMemberResponse:
    membership = await clan_app.add_clan_member(
        uow,
        clan_id=clan_id,
        data=_to_create_clan_membership(clan_id, member_in),
    )
    return to_clan_membership_response(membership)


@router.patch("/{clan_id}/members-link/{user_id}", response_model=ClanMemberResponse)
async def update_clan_member(
    clan_id: UUID,
    user_id: UUID,
    member_in: ClanMemberUpdate,
    uow: UnitOfWorkDep,
    cm: ClanAdminDep,
) -> ClanMemberResponse:
    membership = await clan_app.update_clan_member(
        uow,
        clan_id=clan_id,
        user_id=user_id,
        data=_to_update_clan_membership(member_in),
    )
    return to_clan_membership_response(membership)


@router.delete(
    "/{clan_id}/members-link/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_clan_member(
    clan_id: UUID,
    user_id: UUID,
    uow: UnitOfWorkDep,
    cm: ClanOwnerDep,
) -> None:
    await clan_app.remove_clan_member(uow, clan_id=clan_id, user_id=user_id)
