from uuid import UUID

from app.core.errors import BadRequestError, ForbiddenError, NotFoundError
from app.core.models.identity import (
    AdminUserListItem,
    ClanBriefRecord,
    UpdateUser,
    UserProfile,
    UserRecord,
)
from app.core.models.roles import ClanRole, SystemRole
from app.core.ports.unit_of_work import UnitOfWorkPort

STATUS_MANAGER_ROLES = {ClanRole.OWNER}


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


def _normalize_user_update(data: UpdateUser) -> None:
    if "phone_number" in data.fields_set:
        normalized_phone_number = _normalize_optional_text(data.phone_number)
        if normalized_phone_number is None:
            raise BadRequestError("Phone number must not be blank")
        data.phone_number = normalized_phone_number

    if "full_name" in data.fields_set:
        data.full_name = _normalize_optional_text(data.full_name)

    if "avatar_url" in data.fields_set:
        data.avatar_url = _normalize_optional_text(data.avatar_url)


async def get_user_profile(uow: UnitOfWorkPort, user_id: UUID) -> UserProfile:
    user = await uow.users.get(user_id)
    if not user:
        raise NotFoundError("User not found")

    memberships = await uow.clan_members.list_for_user(user_id)
    clans: list[ClanBriefRecord] = []
    for membership in memberships:
        avatar_url: str | None = None
        if membership.linked_person_id:
            person = await uow.persons.get(
                membership.linked_person_id, membership.clan_id
            )
            if person:
                avatar_url = person.avatar_url
        clans.append(
            ClanBriefRecord(
                id=membership.clan_id,
                name=membership.clan_name or "",
                role=membership.role,
                linked_person_id=membership.linked_person_id,
                linked_person_avatar_url=avatar_url,
            )
        )
    return UserProfile(user=user, clans=clans)


async def update_user_profile(
    uow: UnitOfWorkPort,
    *,
    user_id: UUID,
    current_user_id: UUID,
    data: UpdateUser,
) -> UserRecord:
    if user_id != current_user_id:
        raise ForbiddenError("You can only update your own profile")

    current_user = await uow.users.get(current_user_id)
    if not current_user:
        raise NotFoundError("User not found")

    _normalize_user_update(data)

    if (
        "phone_number" in data.fields_set
        and data.phone_number
        and data.phone_number != current_user.phone_number
    ):
        existing = await uow.users.get_by_phone(data.phone_number)
        if existing and existing.id != current_user.id:
            raise BadRequestError(f"Số điện thoại {data.phone_number} đã được sử dụng.")

    updated_user = await uow.users.update(current_user.id, data)
    await uow.commit()
    return updated_user


async def list_admin_users(
    uow: UnitOfWorkPort,
    *,
    skip: int = 0,
    limit: int = 100,
    search: str | None = None,
) -> tuple[list[AdminUserListItem], int]:
    normalized_search = _normalize_search(search)
    users = await uow.users.list(skip=skip, limit=limit, search=normalized_search)
    total = await uow.users.count_filtered(search=normalized_search)
    return users, total


async def update_user_as_system_admin(
    uow: UnitOfWorkPort,
    *,
    user_id: UUID,
    data: UpdateUser,
) -> UserRecord:
    target_user = await uow.users.get(user_id)
    if not target_user:
        raise NotFoundError("User not found")

    _normalize_user_update(data)

    if (
        "phone_number" in data.fields_set
        and data.phone_number
        and data.phone_number != target_user.phone_number
    ):
        existing = await uow.users.get_by_phone(data.phone_number)
        if existing and existing.id != target_user.id:
            raise BadRequestError(f"Số điện thoại {data.phone_number} đã được sử dụng.")

    updated_user = await uow.users.update(target_user.id, data)
    await uow.commit()
    return updated_user


async def _ensure_can_manage_user_status(
    uow: UnitOfWorkPort, current_user_id: UUID, target_user: UserRecord
) -> None:
    if target_user.id == current_user_id:
        raise BadRequestError("Cannot change your own account status")

    actor_memberships = await uow.clan_members.list_for_user(current_user_id)
    target_memberships = await uow.clan_members.list_for_user(target_user.id)
    actor_roles_by_clan = {
        membership.clan_id: membership.role for membership in actor_memberships
    }

    for membership in target_memberships:
        actor_role = actor_roles_by_clan.get(membership.clan_id)
        if actor_role not in STATUS_MANAGER_ROLES:
            continue
        if actor_role == ClanRole.OWNER or membership.role != ClanRole.OWNER:
            return

    raise ForbiddenError(
        "Only a clan owner in a shared clan can change this user's account status"
    )


async def toggle_user_status(
    uow: UnitOfWorkPort,
    *,
    user_id: UUID,
    current_user_id: UUID,
    is_active: bool,
) -> UserRecord:
    target_user = await uow.users.get(user_id)
    if not target_user:
        raise NotFoundError("User not found")

    await _ensure_can_manage_user_status(uow, current_user_id, target_user)
    updated_user = await uow.users.update(
        target_user.id,
        UpdateUser(is_active=is_active, fields_set={"is_active"}),
    )
    await uow.commit()
    return updated_user


async def toggle_user_status_as_system_admin(
    uow: UnitOfWorkPort,
    *,
    user_id: UUID,
    current_user_id: UUID,
    is_active: bool,
) -> UserRecord:
    target_user = await uow.users.get(user_id)
    if not target_user:
        raise NotFoundError("User not found")

    if not is_active:
        if target_user.id == current_user_id:
            raise BadRequestError("Cannot change your own account status")
        if target_user.system_role == SystemRole.ADMIN:
            raise BadRequestError("Cannot deactivate the system admin account")

    updated_user = await uow.users.update(
        target_user.id,
        UpdateUser(is_active=is_active, fields_set={"is_active"}),
    )
    await uow.commit()
    return updated_user
