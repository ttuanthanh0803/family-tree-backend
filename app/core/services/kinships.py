from __future__ import annotations

from uuid import UUID

from app.core.errors import ConflictError, NotFoundError
from app.core.models.kinships import CreateKinship, KinshipRecord, UpdateKinship
from app.core.ports.unit_of_work import UnitOfWorkPort


async def _ensure_editable_persons(
    uow: UnitOfWorkPort,
    *,
    clan_id: UUID,
    person_a_id: UUID,
    person_b_id: UUID,
) -> None:
    if not await uow.persons.has_affiliation(person_a_id, clan_id):
        raise NotFoundError("Person A is not editable in this clan")
    if not await uow.persons.has_affiliation(person_b_id, clan_id):
        raise NotFoundError("Person B is not editable in this clan")


async def get_kinship(
    uow: UnitOfWorkPort,
    kinship_id: UUID,
    clan_id: UUID,
) -> KinshipRecord:
    kinship = await uow.kinships.get(kinship_id, clan_id)
    if not kinship:
        raise NotFoundError("Kinship not found")
    return kinship


async def create_kinship(
    uow: UnitOfWorkPort,
    *,
    clan_id: UUID,
    data: CreateKinship,
) -> KinshipRecord:
    await _ensure_editable_persons(
        uow,
        clan_id=clan_id,
        person_a_id=data.person_a_id,
        person_b_id=data.person_b_id,
    )
    if await uow.kinships.find_duplicate(clan_id, data):
        raise ConflictError("This kinship already exists")
    kinship = await uow.kinships.create(clan_id, data)
    await uow.commit()
    return kinship


async def update_kinship(
    uow: UnitOfWorkPort,
    *,
    kinship_id: UUID,
    clan_id: UUID,
    data: UpdateKinship,
) -> KinshipRecord:
    if not await uow.kinships.get(kinship_id, clan_id):
        raise NotFoundError("Kinship not found")
    kinship = await uow.kinships.update(kinship_id, clan_id, data)
    await uow.commit()
    return kinship


async def delete_kinship(
    uow: UnitOfWorkPort,
    *,
    kinship_id: UUID,
    clan_id: UUID,
) -> None:
    deleted = await uow.kinships.delete(kinship_id, clan_id)
    if not deleted:
        raise NotFoundError("Kinship not found")
    await uow.commit()
