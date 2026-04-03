from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import (
    AppException,
    ForbiddenException,
    UserAlreadyExistsException,
    UserNotFoundException,
)
from app.models.user import User
from app.repositories.user import user_repo
from app.schemas.user import UserSelfUpdate

STATUS_MANAGER_ROLES = {"owner", "admin"}


async def get_user(db: AsyncSession, user_id: UUID) -> User:
    user = await user_repo.get(db, user_id)
    if not user:
        raise UserNotFoundException()
    return user


async def update_user(
    db: AsyncSession, user_id: UUID, user_in: UserSelfUpdate, current_user: User
) -> User:
    if user_id != current_user.id:
        raise ForbiddenException("You can only update your own profile")

    update_data = user_in.model_dump(exclude_unset=True)

    new_phone = update_data.get("phone_number")
    if new_phone and new_phone != current_user.phone_number:
        existing = await user_repo.get_by_phone(db, new_phone)
        if existing and existing.id != current_user.id:
            raise UserAlreadyExistsException(
                f"Số điện thoại {new_phone} đã được sử dụng."
            )

    updated_user = await user_repo.update_from_dict(
        db, user=current_user, update_data=update_data
    )
    await db.commit()
    return updated_user


async def _ensure_can_manage_user_status(
    db: AsyncSession, current_user: User, target_user: User
) -> None:
    if target_user.id == current_user.id:
        raise AppException("Cannot change your own account status", status_code=400)

    from app.repositories.clan_member import clan_member_repo

    actor_memberships = await clan_member_repo.get_clans_of_user(db, current_user.id)
    target_memberships = await clan_member_repo.get_clans_of_user(db, target_user.id)
    actor_roles_by_clan = {membership.clan_id: membership.role for membership in actor_memberships}

    for membership in target_memberships:
        actor_role = actor_roles_by_clan.get(membership.clan_id)
        if actor_role not in STATUS_MANAGER_ROLES:
            continue
        if actor_role == "owner" or membership.role != "owner":
            return

    raise ForbiddenException(
        "Only a clan owner or admin in a shared clan can change this user's account status"
    )


async def toggle_user_status(
    db: AsyncSession, user_id: UUID, is_active: bool, current_user: User
) -> User:
    user = await user_repo.get(db, user_id)
    if not user:
        raise UserNotFoundException()

    await _ensure_can_manage_user_status(db, current_user, user)

    result = await user_repo.update_from_dict(
        db, user=user, update_data={"is_active": is_active}
    )
    await db.commit()
    return result
