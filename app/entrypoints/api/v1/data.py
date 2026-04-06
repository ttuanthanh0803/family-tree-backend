from fastapi import APIRouter
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from app.core.models.data_transfer import (
    ImportDataset,
    ImportedMemberRecord,
    ImportedRelationshipRecord,
)
from app.core.services import data_transfer as data_transfer_app
from app.entrypoints.api.dependencies import ClanAdminDep, ClanViewerDep, UnitOfWorkDep
from app.entrypoints.api.mappers import export_dataset_to_dict
from app.entrypoints.api.schemas.data import ImportPayload

router = APIRouter(tags=["Data"])


def _to_import_dataset(payload: ImportPayload) -> ImportDataset:
    return ImportDataset(
        version=payload.version,
        persons=[
            ImportedMemberRecord(
                id=person.id,
                full_name=person.full_name,
                gender=person.gender,
                birth_year=person.birth_year,
                birth_month=person.birth_month,
                birth_day=person.birth_day,
                death_year=person.death_year,
                death_month=person.death_month,
                death_day=person.death_day,
                death_month_lunar=person.death_month_lunar,
                death_day_lunar=person.death_day_lunar,
                is_deceased=person.is_deceased,
                is_in_law=person.is_in_law,
                birth_order=person.birth_order,
                generation=person.generation,
                other_names=person.other_names,
                avatar_url=person.avatar_url,
                note=person.note,
                phone_number=person.phone_number,
                occupation=person.occupation,
                current_residence=person.current_residence,
            )
            for person in payload.persons
        ],
        relationships=[
            ImportedRelationshipRecord(
                id=relationship.id,
                type=relationship.type,
                person_a_id=relationship.person_a_id,
                person_b_id=relationship.person_b_id,
                note=relationship.note,
                event_year=relationship.event_year,
                event_month=relationship.event_month,
                event_day=relationship.event_day,
                end_year=relationship.end_year,
                end_month=relationship.end_month,
                end_day=relationship.end_day,
                is_active=relationship.is_active,
            )
            for relationship in payload.relationships
        ],
    )


@router.get("/export")
async def export_data(
    uow: UnitOfWorkDep,
    cm: ClanViewerDep,
) -> JSONResponse:
    dataset = await data_transfer_app.export_clan_data(uow, cm.clan_id)
    return JSONResponse(content=jsonable_encoder(export_dataset_to_dict(dataset)))


@router.post("/import")
async def import_data(
    payload: ImportPayload,
    uow: UnitOfWorkDep,
    cm: ClanAdminDep,
) -> dict:
    await data_transfer_app.import_clan_data(
        uow,
        cm.clan_id,
        _to_import_dataset(payload),
    )
    return {"message": "Import successful"}
