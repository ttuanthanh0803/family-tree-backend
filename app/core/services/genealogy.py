from uuid import UUID

from app.core.errors import BadRequestError, ConflictError, NotFoundError
from app.core.models.genealogy import (
    CreateMember,
    CreateRelationship,
    MemberRecord,
    RelationshipRecord,
    UpdateMember,
    UpdateRelationship,
)
from app.core.models.identity import (
    CreateClanMembership,
    CreateUser,
    UpdateClanMembership,
)
from app.core.ports.security import PasswordHasherPort
from app.core.ports.unit_of_work import UnitOfWorkPort
from app.infrastructure.lunar import compute_lunar_death_date


def _compute_lunar_dates(
    death_year: int | None,
    death_month: int | None,
    death_day: int | None,
) -> tuple[int | None, int | None]:
    return compute_lunar_death_date(death_year, death_month, death_day)


async def list_members(
    uow: UnitOfWorkPort, clan_id: UUID, *, skip: int = 0, limit: int = 100
) -> list[MemberRecord]:
    return await uow.members.list(clan_id, skip=skip, limit=limit)


async def get_member(uow: UnitOfWorkPort, member_id: UUID, clan_id: UUID) -> MemberRecord:
    member = await uow.members.get(member_id, clan_id)
    if not member:
        raise NotFoundError("Member not found")
    return member


async def _ensure_phone_is_available(
    uow: UnitOfWorkPort,
    *,
    clan_id: UUID,
    phone_number: str,
    member_name: str,
    exclude_id: UUID | None = None,
) -> None:
    existing = await uow.members.get_by_phone(phone_number, clan_id)
    if not existing or existing.id == exclude_id:
        return

    if existing.full_name.lower() == member_name.lower():
        raise BadRequestError(
            f"Số điện thoại {phone_number} đã được đăng ký cho người khác. "
            f"Hãy xác nhận đây là thành viên mà bạn muốn thêm vào."
        )
    raise BadRequestError(
        f"Số điện thoại {phone_number} đã được đăng ký cho thành viên "
        f"[{existing.full_name}]."
    )


async def _auto_link_user(
    uow: UnitOfWorkPort,
    password_hasher: PasswordHasherPort,
    *,
    member: MemberRecord,
    clan_id: UUID,
) -> None:
    if not member.phone_number:
        return

    existing_user = await uow.users.get_by_phone(member.phone_number)
    if not existing_user:
        existing_user = await uow.users.create(
            CreateUser(
                phone_number=member.phone_number,
                hashed_password=password_hasher.hash_password(member.phone_number),
                full_name=member.full_name,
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
                role="viewer",
                linked_member_id=member.id,
            )
        )
    elif clan_membership.linked_member_id is None:
        await uow.clan_members.update(
            clan_id,
            existing_user.id,
            data=UpdateClanMembership(
                linked_member_id=member.id,
                fields_set={"linked_member_id"},
            ),
        )


async def create_member(
    uow: UnitOfWorkPort,
    password_hasher: PasswordHasherPort,
    *,
    clan_id: UUID,
    data: CreateMember,
) -> MemberRecord:
    if data.phone_number:
        await _ensure_phone_is_available(
            uow,
            clan_id=clan_id,
            phone_number=data.phone_number,
            member_name=data.full_name,
        )

    lunar_month, lunar_day = _compute_lunar_dates(
        data.death_year, data.death_month, data.death_day
    )
    member = await uow.members.create(
        clan_id,
        CreateMember(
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
        ),
    )
    await _auto_link_user(
        uow,
        password_hasher,
        member=member,
        clan_id=clan_id,
    )
    await uow.commit()
    return member


async def update_member(
    uow: UnitOfWorkPort,
    *,
    member_id: UUID,
    clan_id: UUID,
    data: UpdateMember,
) -> MemberRecord:
    member = await uow.members.get(member_id, clan_id)
    if not member:
        raise NotFoundError("Member not found")

    if (
        "phone_number" in data.fields_set
        and data.phone_number
        and data.phone_number != member.phone_number
    ):
        await _ensure_phone_is_available(
            uow,
            clan_id=clan_id,
            phone_number=data.phone_number,
            member_name=data.full_name or member.full_name,
            exclude_id=member_id,
        )

    death_year = data.death_year if data.death_year is not None else member.death_year
    death_month = (
        data.death_month if data.death_month is not None else member.death_month
    )
    death_day = data.death_day if data.death_day is not None else member.death_day
    death_fields_changed = any(
        field_name in data.fields_set
        for field_name in ("death_year", "death_month", "death_day")
    )

    update_data = data
    if death_fields_changed:
        lunar_month, lunar_day = _compute_lunar_dates(death_year, death_month, death_day)
        update_data = UpdateMember(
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

    updated_member = await uow.members.update(member_id, clan_id, update_data)
    await uow.commit()
    return updated_member


async def delete_member(uow: UnitOfWorkPort, member_id: UUID, clan_id: UUID) -> None:
    deleted = await uow.members.delete(member_id, clan_id)
    if not deleted:
        raise NotFoundError("Member not found")
    await uow.commit()


async def list_relationships(
    uow: UnitOfWorkPort, clan_id: UUID, *, skip: int = 0, limit: int = 100
) -> list[RelationshipRecord]:
    return await uow.relationships.list(clan_id, skip=skip, limit=limit)


async def get_relationship(
    uow: UnitOfWorkPort, relationship_id: UUID, clan_id: UUID
) -> RelationshipRecord:
    relationship = await uow.relationships.get(relationship_id, clan_id)
    if not relationship:
        raise NotFoundError("Relationship not found")
    return relationship


async def _ensure_members_exist(
    uow: UnitOfWorkPort,
    *,
    clan_id: UUID,
    person_a_id: UUID,
    person_b_id: UUID,
) -> None:
    if not await uow.members.get(person_a_id, clan_id):
        raise NotFoundError(f"Thành viên A (id={person_a_id}) không tồn tại")
    if not await uow.members.get(person_b_id, clan_id):
        raise NotFoundError(f"Thành viên B (id={person_b_id}) không tồn tại")


async def create_relationship(
    uow: UnitOfWorkPort,
    *,
    clan_id: UUID,
    data: CreateRelationship,
) -> RelationshipRecord:
    await _ensure_members_exist(
        uow,
        clan_id=clan_id,
        person_a_id=data.person_a_id,
        person_b_id=data.person_b_id,
    )
    if await uow.relationships.find_duplicate(clan_id, data):
        raise ConflictError("Mối quan hệ này đã tồn tại")

    relationship = await uow.relationships.create(clan_id, data)
    await uow.commit()
    return relationship


async def update_relationship(
    uow: UnitOfWorkPort,
    *,
    relationship_id: UUID,
    clan_id: UUID,
    data: UpdateRelationship,
) -> RelationshipRecord:
    if not await uow.relationships.get(relationship_id, clan_id):
        raise NotFoundError("Relationship not found")
    relationship = await uow.relationships.update(relationship_id, clan_id, data)
    await uow.commit()
    return relationship


async def delete_relationship(
    uow: UnitOfWorkPort, relationship_id: UUID, clan_id: UUID
) -> None:
    deleted = await uow.relationships.delete(relationship_id, clan_id)
    if not deleted:
        raise NotFoundError("Relationship not found")
    await uow.commit()
