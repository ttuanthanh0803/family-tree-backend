from uuid import UUID

from fastapi import APIRouter, status

from app.core.models.kinships import CreateKinship, UpdateKinship
from app.core.services import kinships as kinship_app
from app.entrypoints.api.dependencies import (
    QueryClanEditorDep,
    QueryClanMemberDep,
    UnitOfWorkDep,
)
from app.entrypoints.api.mappers import to_kinship_response
from app.entrypoints.api.schemas.kinship import (
    KinshipCreate,
    KinshipResponse,
    KinshipUpdate,
)

router = APIRouter(tags=["Kinships"])


def _to_create_kinship(data: KinshipCreate) -> CreateKinship:
    return CreateKinship(
        type=data.type,
        person_a_id=data.person_a_id,
        person_b_id=data.person_b_id,
        note=data.note,
        event_year=data.event_year,
        event_month=data.event_month,
        event_day=data.event_day,
        end_year=data.end_year,
        end_month=data.end_month,
        end_day=data.end_day,
        is_active=data.is_active,
    )


def _to_update_kinship(data: KinshipUpdate) -> UpdateKinship:
    return UpdateKinship(
        type=data.type,
        note=data.note,
        event_year=data.event_year,
        event_month=data.event_month,
        event_day=data.event_day,
        end_year=data.end_year,
        end_month=data.end_month,
        end_day=data.end_day,
        is_active=data.is_active,
        fields_set=set(data.model_fields_set),
    )


@router.get("/{kinship_id}", response_model=KinshipResponse)
async def read_kinship(
    kinship_id: UUID,
    uow: UnitOfWorkDep,
    cm: QueryClanMemberDep,
) -> KinshipResponse:
    kinship = await kinship_app.get_kinship(uow, kinship_id, cm.clan_id)
    return to_kinship_response(kinship)


@router.post("", response_model=KinshipResponse, status_code=status.HTTP_201_CREATED)
async def create_kinship(
    payload: KinshipCreate,
    uow: UnitOfWorkDep,
    cm: QueryClanEditorDep,
) -> KinshipResponse:
    kinship = await kinship_app.create_kinship(
        uow,
        clan_id=cm.clan_id,
        data=_to_create_kinship(payload),
    )
    return to_kinship_response(kinship)


@router.patch("/{kinship_id}", response_model=KinshipResponse)
async def update_kinship(
    kinship_id: UUID,
    payload: KinshipUpdate,
    uow: UnitOfWorkDep,
    cm: QueryClanEditorDep,
) -> KinshipResponse:
    kinship = await kinship_app.update_kinship(
        uow,
        kinship_id=kinship_id,
        clan_id=cm.clan_id,
        data=_to_update_kinship(payload),
    )
    return to_kinship_response(kinship)


@router.delete("/{kinship_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_kinship(
    kinship_id: UUID,
    uow: UnitOfWorkDep,
    cm: QueryClanEditorDep,
) -> None:
    await kinship_app.delete_kinship(uow, kinship_id=kinship_id, clan_id=cm.clan_id)
