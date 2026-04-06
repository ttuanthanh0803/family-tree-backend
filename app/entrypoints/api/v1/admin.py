from uuid import UUID

from fastapi import APIRouter, Query

from app.core.models.identity import UpdateClan, UpdateUser
from app.core.services import admin as admin_app
from app.core.services import clans as clan_app
from app.core.services import users as user_app
from app.entrypoints.api.dependencies import SystemAdminDep, UnitOfWorkDep
from app.entrypoints.api.mappers import (
    to_admin_clan_response,
    to_admin_dashboard_response,
    to_admin_user_list_item_response,
    to_user_response,
)
from app.entrypoints.api.schemas.admin import (
    AdminClanListResponse,
    AdminClanResponse,
    AdminClanUpdate,
    AdminDashboardResponse,
    AdminUserListResponse,
    AdminUserUpdate,
    TransferClanOwnerRequest,
)
from app.entrypoints.api.schemas.user import UserResponse
from app.entrypoints.api.v1.params import DEFAULT_LIST_LIMIT, MAX_PAGE_LIMIT

router = APIRouter(tags=["Admin"])


def _to_update_user(data: AdminUserUpdate) -> UpdateUser:
    return UpdateUser(
        phone_number=data.phone_number,
        full_name=data.full_name,
        avatar_url=data.avatar_url,
        must_change_password=data.must_change_password,
        fields_set=set(data.model_fields_set),
    )


def _to_update_clan(data: AdminClanUpdate) -> UpdateClan:
    return UpdateClan(
        name=data.name,
        description=data.description,
        avatar_url=data.avatar_url,
        fields_set=set(data.model_fields_set),
    )


@router.get("/dashboard", response_model=AdminDashboardResponse)
async def read_admin_dashboard(
    uow: UnitOfWorkDep,
    system_admin: SystemAdminDep,
) -> AdminDashboardResponse:
    summary = await admin_app.get_dashboard_summary(uow)
    return to_admin_dashboard_response(summary)


@router.get("/users", response_model=AdminUserListResponse)
async def list_admin_users(
    uow: UnitOfWorkDep,
    system_admin: SystemAdminDep,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_LIST_LIMIT, ge=1, le=MAX_PAGE_LIMIT),
    search: str | None = Query(default=None),
) -> AdminUserListResponse:
    items, total = await user_app.list_admin_users(
        uow,
        skip=skip,
        limit=limit,
        search=search,
    )
    return AdminUserListResponse(
        items=[to_admin_user_list_item_response(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.patch("/users/{user_id}", response_model=UserResponse)
async def update_admin_user(
    user_id: UUID,
    user_in: AdminUserUpdate,
    uow: UnitOfWorkDep,
    system_admin: SystemAdminDep,
) -> UserResponse:
    user = await user_app.update_user_as_system_admin(
        uow,
        user_id=user_id,
        data=_to_update_user(user_in),
    )
    return to_user_response(user)


@router.patch("/users/{user_id}/status", response_model=UserResponse)
async def update_admin_user_status(
    user_id: UUID,
    is_active: bool,
    uow: UnitOfWorkDep,
    system_admin: SystemAdminDep,
) -> UserResponse:
    user = await user_app.toggle_user_status_as_system_admin(
        uow,
        user_id=user_id,
        current_user_id=system_admin.id,
        is_active=is_active,
    )
    return to_user_response(user)


@router.get("/clans", response_model=AdminClanListResponse)
async def list_admin_clans(
    uow: UnitOfWorkDep,
    system_admin: SystemAdminDep,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_LIST_LIMIT, ge=1, le=MAX_PAGE_LIMIT),
    search: str | None = Query(default=None),
) -> AdminClanListResponse:
    items, total = await clan_app.list_admin_clans(
        uow,
        skip=skip,
        limit=limit,
        search=search,
    )
    return AdminClanListResponse(
        items=[to_admin_clan_response(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/clans/{clan_id}", response_model=AdminClanResponse)
async def read_admin_clan(
    clan_id: UUID,
    uow: UnitOfWorkDep,
    system_admin: SystemAdminDep,
) -> AdminClanResponse:
    clan = await clan_app.get_admin_clan(uow, clan_id)
    return to_admin_clan_response(clan)


@router.patch("/clans/{clan_id}", response_model=AdminClanResponse)
async def update_admin_clan(
    clan_id: UUID,
    clan_in: AdminClanUpdate,
    uow: UnitOfWorkDep,
    system_admin: SystemAdminDep,
) -> AdminClanResponse:
    await clan_app.update_clan(
        uow,
        clan_id=clan_id,
        data=_to_update_clan(clan_in),
    )
    clan = await clan_app.get_admin_clan(uow, clan_id)
    return to_admin_clan_response(clan)


@router.post("/clans/{clan_id}/transfer-owner", response_model=AdminClanResponse)
async def transfer_admin_clan_owner(
    clan_id: UUID,
    payload: TransferClanOwnerRequest,
    uow: UnitOfWorkDep,
    system_admin: SystemAdminDep,
) -> AdminClanResponse:
    clan = await clan_app.transfer_clan_owner(
        uow,
        clan_id=clan_id,
        new_owner_user_id=payload.owner_user_id,
    )
    return to_admin_clan_response(clan)
