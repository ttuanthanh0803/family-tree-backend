from __future__ import annotations

from uuid import UUID

from app.core.errors import BadRequestError, ConflictError, NotFoundError
from app.core.models.identity import (
    CreateClanMembership,
    CreateUser,
    UpdateClanMembership,
)
from app.core.models.merge_candidates import CreateMergeCandidate
from app.core.models.persons import CreatePerson, PersonRecord, UpdatePerson
from app.core.models.roles import ClanRole
from app.core.ports.security import PasswordHasherPort
from app.core.ports.unit_of_work import UnitOfWorkPort
from app.infrastructure.lunar import compute_lunar_death_date


def _compute_lunar_dates(
    death_year: int | None,
    death_month: int | None,
    death_day: int | None,
) -> tuple[int | None, int | None]:
    return compute_lunar_death_date(death_year, death_month, death_day)


async def list_persons(
    uow: UnitOfWorkPort,
    clan_id: UUID,
    *,
    skip: int = 0,
    limit: int = 100,
    search: str | None = None,
) -> list[PersonRecord]:
    return await uow.persons.list(clan_id, skip=skip, limit=limit, search=search)


async def search_visible_persons(
    uow: UnitOfWorkPort,
    clan_id: UUID,
    *,
    query: str | None = None,
    anchor_person_id: UUID | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[PersonRecord]:
    return await uow.persons.search_visible(
        clan_id,
        query=query,
        anchor_person_id=anchor_person_id,
        skip=skip,
        limit=limit,
    )


async def get_person(
    uow: UnitOfWorkPort,
    person_id: UUID,
    clan_id: UUID,
) -> PersonRecord:
    person = await uow.persons.get(person_id, clan_id)
    if not person:
        raise NotFoundError("Person not found")
    return person


async def _auto_link_user(
    uow: UnitOfWorkPort,
    password_hasher: PasswordHasherPort,
    *,
    person: PersonRecord,
    clan_id: UUID,
) -> None:
    if not person.phone_number:
        return

    existing_user = await uow.users.get_by_phone(person.phone_number)
    if not existing_user:
        existing_user = await uow.users.create(
            CreateUser(
                phone_number=person.phone_number,
                hashed_password=password_hasher.hash_password(person.phone_number),
                full_name=person.full_name,
                must_change_password=True,
            )
        )

    clan_membership = await uow.clan_members.get_by_clan_and_user(
        clan_id, existing_user.id
    )
    if not clan_membership:
        await uow.clan_members.create(
            CreateClanMembership(
                clan_id=clan_id,
                user_id=existing_user.id,
                role=ClanRole.MEMBER,
                linked_person_id=person.id,
            )
        )
        return

    if clan_membership.linked_person_id is None:
        await uow.clan_members.update(
            clan_id,
            existing_user.id,
            UpdateClanMembership(
                linked_person_id=person.id,
                fields_set={"linked_person_id"},
            ),
        )
        return

    if clan_membership.linked_person_id != person.id:
        raise ConflictError("This user is already linked to a different person")


async def _create_merge_candidates(
    uow: UnitOfWorkPort,
    person: PersonRecord,
) -> None:
    if not person.birth_year:
        return
    similar_people = await uow.persons.find_similar(
        full_name=person.full_name,
        birth_year=person.birth_year,
        exclude_person_id=person.id,
    )
    for similar_person in similar_people:
        await uow.merge_candidates.create(
            CreateMergeCandidate(
                person_ids=[person.id, similar_person.id],
                reasons=["same_full_name_and_birth_year"],
            )
        )


async def create_person(
    uow: UnitOfWorkPort,
    password_hasher: PasswordHasherPort,
    *,
    data: CreatePerson,
) -> PersonRecord:
    if data.phone_number:
        existing_person = await uow.persons.get_by_phone(data.phone_number)
        if existing_person is not None:
            merged = await uow.persons.ensure_affiliation(
                existing_person.id,
                data.clan_id,
                kind=data.affiliation_kind,
                is_primary=data.is_primary,
            )
            await _auto_link_user(
                uow,
                password_hasher,
                person=merged,
                clan_id=data.clan_id,
            )
            await uow.commit()
            return merged

    lunar_month, lunar_day = _compute_lunar_dates(
        data.death_year, data.death_month, data.death_day
    )
    person = await uow.persons.create(
        CreatePerson(
            clan_id=data.clan_id,
            full_name=data.full_name,
            gender=data.gender,
            birth_year=data.birth_year,
            birth_month=data.birth_month,
            birth_day=data.birth_day,
            death_year=data.death_year,
            death_month=data.death_month,
            death_day=data.death_day,
            death_month_lunar=lunar_month,
            death_day_lunar=lunar_day,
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
    )
    await _auto_link_user(
        uow,
        password_hasher,
        person=person,
        clan_id=data.clan_id,
    )
    await _create_merge_candidates(uow, person)
    await uow.commit()
    return person


async def update_person(
    uow: UnitOfWorkPort,
    *,
    person_id: UUID,
    clan_id: UUID,
    data: UpdatePerson,
) -> PersonRecord:
    current_person = await uow.persons.get(person_id, clan_id)
    if not current_person:
        raise NotFoundError("Person not found")

    if (
        "phone_number" in data.fields_set
        and data.phone_number
        and data.phone_number != current_person.phone_number
    ):
        existing = await uow.persons.get_by_phone(data.phone_number)
        if existing and existing.id != current_person.id:
            raise ConflictError("Phone number is already linked to another person")

    death_year = data.death_year if data.death_year is not None else current_person.death_year
    death_month = (
        data.death_month if data.death_month is not None else current_person.death_month
    )
    death_day = data.death_day if data.death_day is not None else current_person.death_day
    if any(
        field_name in data.fields_set
        for field_name in ("death_year", "death_month", "death_day")
    ):
        lunar_month, lunar_day = _compute_lunar_dates(death_year, death_month, death_day)
        data = UpdatePerson(
            full_name=data.full_name,
            gender=data.gender,
            birth_year=data.birth_year,
            birth_month=data.birth_month,
            birth_day=data.birth_day,
            death_year=data.death_year,
            death_month=data.death_month,
            death_day=data.death_day,
            death_month_lunar=lunar_month,
            death_day_lunar=lunar_day,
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
            fields_set=set(data.fields_set) | {"death_month_lunar", "death_day_lunar"},
        )

    person = await uow.persons.update(person_id, clan_id, data)
    await uow.commit()
    return person


async def delete_person(
    uow: UnitOfWorkPort,
    *,
    person_id: UUID,
    clan_id: UUID,
) -> None:
    memberships = await uow.clan_members.list_for_clan(clan_id)
    for membership in memberships:
        if (
            membership.linked_person_id == person_id
            and membership.role == ClanRole.OWNER
        ):
            raise BadRequestError(
                "Cannot delete the person linked to the clan owner"
            )

    for membership in memberships:
        if membership.linked_person_id == person_id:
            await uow.clan_members.update(
                clan_id,
                membership.user_id,
                UpdateClanMembership(
                    linked_person_id=None,
                    fields_set={"linked_person_id"},
                ),
            )
    deleted = await uow.persons.delete(person_id, clan_id)
    if not deleted:
        raise NotFoundError("Person not found")
    await uow.commit()
