from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.core.models.genealogy import CreateRelationship, UpdateRelationship
from app.core.services import genealogy as genealogy_app
from app.entrypoints.api.dependencies import ClanEditorDep, ClanViewerDep, UnitOfWorkDep
from app.entrypoints.api.mappers import to_relationship_response
from app.entrypoints.api.schemas.relationship import (
    RelationshipCreate,
    RelationshipResponse,
    RelationshipUpdate,
)
from app.entrypoints.api.v1.params import DEFAULT_LIST_LIMIT, MAX_PAGE_LIMIT

router = APIRouter(tags=["Relationships"])

RelationshipSkip = Annotated[int, Query(ge=0)]
RelationshipLimit = Annotated[int, Query(ge=1, le=MAX_PAGE_LIMIT)]


def _to_create_relationship(data: RelationshipCreate) -> CreateRelationship:
    return CreateRelationship(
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


def _to_update_relationship(data: RelationshipUpdate) -> UpdateRelationship:
    return UpdateRelationship(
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


@router.get("", response_model=list[RelationshipResponse])
async def read_relationships(
    uow: UnitOfWorkDep,
    cm: ClanViewerDep,
    skip: RelationshipSkip = 0,
    limit: RelationshipLimit = DEFAULT_LIST_LIMIT,
) -> list[RelationshipResponse]:
    relationships = await genealogy_app.list_relationships(
        uow,
        cm.clan_id,
        skip=skip,
        limit=limit,
    )
    return [to_relationship_response(item) for item in relationships]


@router.post("", response_model=RelationshipResponse, status_code=status.HTTP_201_CREATED)
async def create_relationship(
    rel_in: RelationshipCreate,
    uow: UnitOfWorkDep,
    cm: ClanEditorDep,
) -> RelationshipResponse:
    relationship = await genealogy_app.create_relationship(
        uow,
        clan_id=cm.clan_id,
        data=_to_create_relationship(rel_in),
    )
    return to_relationship_response(relationship)


@router.patch("/{relationship_id}", response_model=RelationshipResponse)
async def update_relationship(
    relationship_id: UUID,
    rel_in: RelationshipUpdate,
    uow: UnitOfWorkDep,
    cm: ClanEditorDep,
) -> RelationshipResponse:
    relationship = await genealogy_app.update_relationship(
        uow,
        relationship_id=relationship_id,
        clan_id=cm.clan_id,
        data=_to_update_relationship(rel_in),
    )
    return to_relationship_response(relationship)


@router.delete("/{relationship_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_relationship(
    relationship_id: UUID,
    uow: UnitOfWorkDep,
    cm: ClanEditorDep,
) -> None:
    await genealogy_app.delete_relationship(uow, relationship_id, cm.clan_id)
