from uuid import UUID

from app.core.errors import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.core.models.identity import (
    AdminClanListItem,
    ClanMembershipRecord,
    ClanRecord,
    CreateClan,
    CreateClanMembership,
    UpdateClan,
    UpdateClanMembership,
)
from app.core.models.roles import ASSIGNABLE_CLAN_ROLES, ClanRole
from app.core.ports.unit_of_work import UnitOfWorkPort

CLAN_OWNER_ROLE = ClanRole.OWNER


def _normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None

    normalized_value = value.strip()
    return normalized_value or None


def _normalize_search(search: str | None) -> str | None:
    if search is None:
        return None

    normalized_search = search.strip()
    return normalized_search or None


def _normalize_clan_update(data: UpdateClan) -> None:
    if "name" in data.fields_set:
        normalized_name = _normalize_optional_text(data.name)
        if normalized_name is None:
            raise BadRequestError("Clan name must not be blank")
        data.name = normalized_name

    if "description" in data.fields_set:
        data.description = _normalize_optional_text(data.description)

    if "avatar_url" in data.fields_set:
        data.avatar_url = _normalize_optional_text(data.avatar_url)


async def list_user_clans(uow: UnitOfWorkPort, user_id: UUID) -> list[ClanRecord]:
    return await uow.clans.list_for_user(user_id)


async def list_admin_clans(
    uow: UnitOfWorkPort,
    *,
    skip: int = 0,
    limit: int = 100,
    search: str | None = None,
) -> tuple[list[AdminClanListItem], int]:
    normalized_search = _normalize_search(search)
    clans = await uow.clans.list(skip=skip, limit=limit, search=normalized_search)
    total = await uow.clans.count_filtered(search=normalized_search)
    return clans, total


async def get_admin_clan(uow: UnitOfWorkPort, clan_id: UUID) -> AdminClanListItem:
    clan = await uow.clans.get_admin_view(clan_id)
    if not clan:
        raise NotFoundError("Clan not found")
    return clan


async def get_clan(uow: UnitOfWorkPort, clan_id: UUID) -> ClanRecord:
    clan = await uow.clans.get(clan_id)
    if not clan:
        raise NotFoundError("Clan not found")
    return clan


async def create_clan(
    uow: UnitOfWorkPort, *, created_by: UUID, owner_user_id: UUID, data: CreateClan
) -> ClanRecord:
    owner = await uow.users.get(owner_user_id)
    if not owner:
        raise NotFoundError("Owner user not found")
    if not owner.is_active:
        raise BadRequestError("Owner user must be active")
    normalized_name = data.name.strip()
    if not normalized_name:
        raise BadRequestError("Clan name must not be blank")

    clan = await uow.clans.create(
        CreateClan(
            name=normalized_name,
            description=_normalize_optional_text(data.description),
            avatar_url=_normalize_optional_text(data.avatar_url),
            created_by=created_by,
        )
    )
    await uow.clan_members.create(
        CreateClanMembership(
            clan_id=clan.id,
            user_id=owner_user_id,
            role=CLAN_OWNER_ROLE,
        )
    )
    await uow.commit()
    return clan


async def update_clan(
    uow: UnitOfWorkPort, *, clan_id: UUID, data: UpdateClan
) -> ClanRecord:
    if not await uow.clans.get(clan_id):
        raise NotFoundError("Clan not found")
    _normalize_clan_update(data)
    clan = await uow.clans.update(clan_id, data)
    await uow.commit()
    return clan


async def transfer_clan_owner(
    uow: UnitOfWorkPort,
    *,
    clan_id: UUID,
    new_owner_user_id: UUID,
) -> AdminClanListItem:
    clan = await uow.clans.get(clan_id)
    if not clan:
        raise NotFoundError("Clan not found")

    new_owner = await uow.users.get(new_owner_user_id)
    if not new_owner:
        raise NotFoundError("Owner user not found")
    if not new_owner.is_active:
        raise BadRequestError("Owner user must be active")

    memberships = await uow.clan_members.list_for_clan(clan_id)
    current_owner = next(
        (
            membership
            for membership in memberships
            if membership.role == CLAN_OWNER_ROLE and membership.is_active
        ),
        None,
    )

    if current_owner and current_owner.user_id == new_owner_user_id:
        return await get_admin_clan(uow, clan_id)

    target_membership = next(
        (membership for membership in memberships if membership.user_id == new_owner_user_id),
        None,
    )

    if current_owner and current_owner.user_id != new_owner_user_id:
        await uow.clan_members.update(
            clan_id,
            current_owner.user_id,
            UpdateClanMembership(role=ClanRole.EDITOR, fields_set={"role"}),
        )

    if target_membership:
        fields_set = {"role"}
        is_active = target_membership.is_active
        if not target_membership.is_active:
            is_active = True
            fields_set.add("is_active")
        await uow.clan_members.update(
            clan_id,
            new_owner_user_id,
            UpdateClanMembership(
                role=CLAN_OWNER_ROLE,
                is_active=is_active,
                fields_set=fields_set,
            ),
        )
    else:
        await uow.clan_members.create(
            CreateClanMembership(
                clan_id=clan_id,
                user_id=new_owner_user_id,
                role=CLAN_OWNER_ROLE,
                is_active=True,
            )
        )

    await uow.commit()
    return await get_admin_clan(uow, clan_id)


async def delete_clan(uow: UnitOfWorkPort, clan_id: UUID) -> None:
    deleted = await uow.clans.delete(clan_id)
    if not deleted:
        raise NotFoundError("Clan not found")
    await uow.commit()


async def list_clan_members(
    uow: UnitOfWorkPort, clan_id: UUID
) -> list[ClanMembershipRecord]:
    return await uow.clan_members.list_for_clan(clan_id)


async def require_clan_role(
    uow: UnitOfWorkPort,
    *,
    clan_id: UUID,
    user_id: UUID,
    allowed_roles: set[str],
) -> ClanMembershipRecord:
    membership = await uow.clan_members.get_by_clan_and_user(clan_id, user_id)
    if not membership or not membership.is_active:
        raise ForbiddenError("You are not a member of this clan")
    if membership.role not in allowed_roles:
        raise ForbiddenError("Insufficient permissions in this clan")
    return membership


async def _ensure_user_exists(uow: UnitOfWorkPort, user_id: UUID) -> None:
    if not await uow.users.get(user_id):
        raise NotFoundError("User not found")


async def _validate_linked_person(
    uow: UnitOfWorkPort,
    *,
    clan_id: UUID,
    linked_person_id: UUID | None,
    user_id: UUID | None = None,
) -> None:
    if linked_person_id is None:
        return

    if not await uow.persons.has_affiliation(linked_person_id, clan_id):
        raise NotFoundError("Linked person not found in this clan")

    existing_link = await uow.clan_members.get_by_linked_person(
        clan_id, linked_person_id
    )
    if existing_link and existing_link.user_id != user_id:
        raise ConflictError("This person is already linked to another user")


async def add_clan_member(
    uow: UnitOfWorkPort,
    *,
    clan_id: UUID,
    data: CreateClanMembership,
) -> ClanMembershipRecord:
    if data.role not in ASSIGNABLE_CLAN_ROLES:
        raise BadRequestError("Owner role can only be assigned during clan creation")

    await _ensure_user_exists(uow, data.user_id)
    await _validate_linked_person(
        uow,
        clan_id=clan_id,
        linked_person_id=data.linked_person_id,
        user_id=data.user_id,
    )
    existing = await uow.clan_members.get_by_clan_and_user(clan_id, data.user_id)
    if existing:
        raise ConflictError("User is already a member of this clan")

    membership = await uow.clan_members.create(
        CreateClanMembership(
            clan_id=clan_id,
            user_id=data.user_id,
            role=data.role,
            linked_person_id=data.linked_person_id,
            is_active=data.is_active,
        )
    )
    await uow.commit()
    return membership


async def update_clan_member(
    uow: UnitOfWorkPort,
    *,
    clan_id: UUID,
    user_id: UUID,
    data: UpdateClanMembership,
) -> ClanMembershipRecord:
    membership = await uow.clan_members.get_by_clan_and_user(clan_id, user_id)
    if not membership:
        raise NotFoundError("Clan membership not found")

    if membership.role == CLAN_OWNER_ROLE:
        if "role" in data.fields_set and data.role != CLAN_OWNER_ROLE:
            raise BadRequestError("Owner role changes require a dedicated transfer flow")
        if "is_active" in data.fields_set and data.is_active is False:
            raise BadRequestError("Cannot deactivate the owner of a clan")

    if "role" in data.fields_set and data.role not in ASSIGNABLE_CLAN_ROLES:
        raise BadRequestError("Owner role can only be assigned during clan creation")

    if "linked_person_id" in data.fields_set:
        await _validate_linked_person(
            uow,
            clan_id=clan_id,
            linked_person_id=data.linked_person_id,
            user_id=user_id,
        )

    updated = await uow.clan_members.update(clan_id, user_id, data)
    await uow.commit()
    return updated


async def remove_clan_member(
    uow: UnitOfWorkPort, *, clan_id: UUID, user_id: UUID
) -> None:
    membership = await uow.clan_members.get_by_clan_and_user(clan_id, user_id)
    if not membership:
        raise NotFoundError("Clan membership not found")
    if membership.role == CLAN_OWNER_ROLE:
        raise BadRequestError("Cannot remove the owner of a clan")

    deleted = await uow.clan_members.delete(clan_id, user_id)
    if not deleted:
        raise NotFoundError("Clan membership not found")
    await uow.commit()
