from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.core.models.genealogy import CreateMember, UpdateMember
from app.core.services import genealogy as genealogy_app
from app.entrypoints.api.dependencies import (
    ClanEditorDep,
    ClanViewerDep,
    PasswordHasherDep,
    UnitOfWorkDep,
)
from app.entrypoints.api.mappers import to_member_response
from app.entrypoints.api.schemas.member import (
    MemberCreate,
    MemberResponse,
    MemberUpdate,
)
from app.entrypoints.api.v1.params import DEFAULT_LIST_LIMIT, MAX_PAGE_LIMIT

router = APIRouter(tags=["Members"])

MemberSkip = Annotated[int, Query(ge=0)]
MemberLimit = Annotated[int, Query(ge=1, le=MAX_PAGE_LIMIT)]


def _to_create_member(data: MemberCreate) -> CreateMember:
    return CreateMember(
        full_name=data.full_name,
        gender=data.gender,
        birth_year=data.birth_year,
        birth_month=data.birth_month,
        birth_day=data.birth_day,
        death_year=data.death_year,
        death_month=data.death_month,
        death_day=data.death_day,
        is_deceased=data.is_deceased,
        is_in_law=data.is_in_law,
        birth_order=data.birth_order,
        generation=data.generation,
        other_names=data.other_names,
        avatar_url=data.avatar_url,
        note=data.note,
        phone_number=data.phone_number,
        occupation=data.occupation,
        current_residence=data.current_residence,
    )


def _to_update_member(data: MemberUpdate) -> UpdateMember:
    return UpdateMember(
        full_name=data.full_name,
        gender=data.gender,
        birth_year=data.birth_year,
        birth_month=data.birth_month,
        birth_day=data.birth_day,
        death_year=data.death_year,
        death_month=data.death_month,
        death_day=data.death_day,
        is_deceased=data.is_deceased,
        is_in_law=data.is_in_law,
        birth_order=data.birth_order,
        generation=data.generation,
        other_names=data.other_names,
        avatar_url=data.avatar_url,
        note=data.note,
        phone_number=data.phone_number,
        occupation=data.occupation,
        current_residence=data.current_residence,
        fields_set=set(data.model_fields_set),
    )


@router.get("", response_model=list[MemberResponse])
async def read_members(
    uow: UnitOfWorkDep,
    cm: ClanViewerDep,
    skip: MemberSkip = 0,
    limit: MemberLimit = DEFAULT_LIST_LIMIT,
) -> list[MemberResponse]:
    members = await genealogy_app.list_members(
        uow,
        cm.clan_id,
        skip=skip,
        limit=limit,
    )
    return [to_member_response(item) for item in members]


@router.get("/{member_id}", response_model=MemberResponse)
async def read_member(
    member_id: UUID,
    uow: UnitOfWorkDep,
    cm: ClanViewerDep,
) -> MemberResponse:
    member = await genealogy_app.get_member(uow, member_id, cm.clan_id)
    return to_member_response(member)


@router.post("", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
async def create_member(
    member_in: MemberCreate,
    uow: UnitOfWorkDep,
    password_hasher: PasswordHasherDep,
    cm: ClanEditorDep,
) -> MemberResponse:
    member = await genealogy_app.create_member(
        uow,
        password_hasher,
        clan_id=cm.clan_id,
        data=_to_create_member(member_in),
    )
    return to_member_response(member)


@router.patch("/{member_id}", response_model=MemberResponse)
async def update_member(
    member_id: UUID,
    member_in: MemberUpdate,
    uow: UnitOfWorkDep,
    cm: ClanEditorDep,
) -> MemberResponse:
    member = await genealogy_app.update_member(
        uow,
        member_id=member_id,
        clan_id=cm.clan_id,
        data=_to_update_member(member_in),
    )
    return to_member_response(member)


@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_member(
    member_id: UUID,
    uow: UnitOfWorkDep,
    cm: ClanEditorDep,
) -> None:
    await genealogy_app.delete_member(uow, member_id, cm.clan_id)
