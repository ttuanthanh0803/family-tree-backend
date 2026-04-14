from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query, UploadFile, status

from app.core.constants import ALLOWED_AVATAR_CONTENT_TYPES, MAX_AVATAR_SIZE_BYTES
from app.core.errors import BadRequestError
from app.core.models.persons import CreatePerson, UpdatePerson
from app.core.services import persons as person_app
from app.entrypoints.api.dependencies import (
    ImageStorageDep,
    PasswordHasherDep,
    QueryClanEditorDep,
    QueryClanMemberDep,
    UnitOfWorkDep,
)
from app.entrypoints.api.mappers import to_person_response
from app.entrypoints.api.schemas.person import (
    PersonCreate,
    PersonResponse,
    PersonUpdate,
)
from app.entrypoints.api.v1.params import DEFAULT_LIST_LIMIT, MAX_PAGE_LIMIT

router = APIRouter(tags=["Persons"])

PersonSkip = Annotated[int, Query(ge=0)]
PersonLimit = Annotated[int, Query(ge=1, le=MAX_PAGE_LIMIT)]
PersonSearch = Annotated[str | None, Query()]
PersonScope = Annotated[Literal["clan", "visible"], Query()]
AnchorPersonId = Annotated[UUID | None, Query()]


def _to_create_person(clan_id: UUID, data: PersonCreate) -> CreatePerson:
    return CreatePerson(
        clan_id=clan_id,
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
        affiliation_kind=data.affiliation_kind,
        is_primary=data.is_primary,
    )


def _to_update_person(data: PersonUpdate) -> UpdatePerson:
    return UpdatePerson(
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


@router.get("", response_model=list[PersonResponse])
async def read_people(
    uow: UnitOfWorkDep,
    cm: QueryClanMemberDep,
    skip: PersonSkip = 0,
    limit: PersonLimit = DEFAULT_LIST_LIMIT,
    search: PersonSearch = None,
    scope: PersonScope = "clan",
    anchor_person_id: AnchorPersonId = None,
) -> list[PersonResponse]:
    if scope == "visible":
        people = await person_app.search_visible_persons(
            uow,
            cm.clan_id,
            query=search,
            anchor_person_id=anchor_person_id,
            skip=skip,
            limit=limit,
        )
    else:
        people = await person_app.list_persons(
            uow,
            cm.clan_id,
            skip=skip,
            limit=limit,
            search=search,
        )
    return [to_person_response(person) for person in people]


@router.post("", response_model=PersonResponse, status_code=status.HTTP_201_CREATED)
async def create_person(
    payload: PersonCreate,
    uow: UnitOfWorkDep,
    password_hasher: PasswordHasherDep,
    cm: QueryClanEditorDep,
) -> PersonResponse:
    person = await person_app.create_person(
        uow,
        password_hasher,
        data=_to_create_person(cm.clan_id, payload),
    )
    return to_person_response(person)


@router.get("/{person_id}", response_model=PersonResponse)
async def read_person(
    person_id: UUID,
    uow: UnitOfWorkDep,
    cm: QueryClanMemberDep,
) -> PersonResponse:
    person = await person_app.get_person(uow, person_id, cm.clan_id)
    return to_person_response(person)


@router.patch("/{person_id}", response_model=PersonResponse)
async def update_person(
    person_id: UUID,
    payload: PersonUpdate,
    uow: UnitOfWorkDep,
    cm: QueryClanEditorDep,
) -> PersonResponse:
    person = await person_app.update_person(
        uow,
        person_id=person_id,
        clan_id=cm.clan_id,
        data=_to_update_person(payload),
    )
    return to_person_response(person)


@router.post("/{person_id}/avatar", response_model=PersonResponse)
async def upload_person_avatar(
    person_id: UUID,
    file: UploadFile,
    uow: UnitOfWorkDep,
    image_storage: ImageStorageDep,
    cm: QueryClanEditorDep,
) -> PersonResponse:
    content_type = file.content_type or ""
    if content_type not in ALLOWED_AVATAR_CONTENT_TYPES:
        allowed = ", ".join(sorted(ALLOWED_AVATAR_CONTENT_TYPES))
        raise BadRequestError(f"File type not allowed. Accepted: {allowed}")

    file_data = await file.read()
    if len(file_data) > MAX_AVATAR_SIZE_BYTES:
        max_mb = MAX_AVATAR_SIZE_BYTES // (1024 * 1024)
        raise BadRequestError(f"File size exceeds {max_mb}MB limit")

    avatar_url = image_storage.upload_avatar(file_data, str(person_id))

    data = UpdatePerson(avatar_url=avatar_url, fields_set={"avatar_url"})
    person = await person_app.update_person(
        uow, person_id=person_id, clan_id=cm.clan_id, data=data
    )
    return to_person_response(person)


@router.delete("/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_person(
    person_id: UUID,
    uow: UnitOfWorkDep,
    cm: QueryClanEditorDep,
) -> None:
    await person_app.delete_person(uow, person_id=person_id, clan_id=cm.clan_id)
