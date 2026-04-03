from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AppException, MemberNotFoundException, UserNotFoundException
from app.models.clan import Clan
from app.models.clan_member import ClanMember
from app.repositories.clan import clan_repo
from app.repositories.clan_member import clan_member_repo
from app.repositories.member import member_repo
from app.repositories.user import user_repo
from app.schemas.clan import ClanCreate, ClanUpdate
from app.schemas.clan_member import ClanMemberUpdate

ASSIGNABLE_CLAN_ROLES = {"admin", "editor", "viewer"}
CLAN_OWNER_ROLE = "owner"


async def _ensure_user_exists(db: AsyncSession, user_id: UUID) -> None:
    if not await user_repo.get(db, user_id):
        raise UserNotFoundException()


async def _validate_linked_member(
    db: AsyncSession,
    clan_id: UUID,
    linked_member_id: UUID | None,
    *,
    user_id: UUID | None = None,
) -> None:
    if linked_member_id is None:
        return

    member = await member_repo.get_by_clan(db, linked_member_id, clan_id)
    if not member:
        raise MemberNotFoundException("Linked member not found in this clan")

    existing_link = await clan_member_repo.get_by_linked_member(db, clan_id, linked_member_id)
    if existing_link and existing_link.user_id != user_id:
        raise AppException(
            "This family member is already linked to another user",
            status_code=409,
        )


async def get_user_clans(db: AsyncSession, user_id: UUID) -> list[Clan]:
    return await clan_repo.get_clans_for_user(db, user_id)


async def get_clan(db: AsyncSession, clan_id: UUID) -> Clan:
    clan = await clan_repo.get(db, clan_id)
    if not clan:
        raise AppException("Clan not found", status_code=404)
    return clan


async def create_clan(
    db: AsyncSession, clan_in: ClanCreate, created_by: UUID
) -> Clan:
    clan = Clan(
        name=clan_in.name,
        description=clan_in.description,
        avatar_url=clan_in.avatar_url,
        created_by=created_by,
    )
    db.add(clan)
    await db.flush()
    await db.refresh(clan)

    cm = ClanMember(clan_id=clan.id, user_id=created_by, role="owner")
    db.add(cm)
    await db.flush()

    await db.commit()
    return clan


async def update_clan(
    db: AsyncSession, clan_id: UUID, clan_in: ClanUpdate
) -> Clan:
    clan = await clan_repo.get(db, clan_id)
    if not clan:
        raise AppException("Clan not found", status_code=404)
    result = await clan_repo.update(db, db_obj=clan, obj_in=clan_in)
    await db.commit()
    return result


async def delete_clan(db: AsyncSession, clan_id: UUID) -> None:
    success = await clan_repo.delete(db, clan_id)
    if not success:
        raise AppException("Clan not found", status_code=404)
    await db.commit()


async def get_clan_members(
    db: AsyncSession, clan_id: UUID
) -> list[ClanMember]:
    return await clan_member_repo.get_members_of_clan(db, clan_id)


async def add_clan_member(
    db: AsyncSession,
    clan_id: UUID,
    user_id: UUID,
    role: str = "viewer",
    linked_member_id: UUID | None = None,
) -> ClanMember:
    if role not in ASSIGNABLE_CLAN_ROLES:
        raise AppException(
            "Owner role can only be assigned during clan creation",
            status_code=400,
        )

    await _ensure_user_exists(db, user_id)
    await _validate_linked_member(db, clan_id, linked_member_id, user_id=user_id)

    existing = await clan_member_repo.get_by_clan_and_user(db, clan_id, user_id)
    if existing:
        raise AppException("User is already a member of this clan", status_code=409)

    cm = ClanMember(
        clan_id=clan_id,
        user_id=user_id,
        role=role,
        linked_member_id=linked_member_id,
    )
    db.add(cm)
    await db.flush()
    await db.refresh(cm)
    await db.commit()
    return cm


async def update_clan_member(
    db: AsyncSession,
    clan_id: UUID,
    user_id: UUID,
    member_in: ClanMemberUpdate,
) -> ClanMember:
    cm = await clan_member_repo.get_by_clan_and_user(db, clan_id, user_id)
    if not cm:
        raise AppException("Clan membership not found", status_code=404)

    update_data = member_in.model_dump(exclude_unset=True)

    if cm.role == CLAN_OWNER_ROLE:
        if "role" in update_data and update_data["role"] != CLAN_OWNER_ROLE:
            raise AppException(
                "Owner role changes require a dedicated transfer flow",
                status_code=400,
            )
        if "is_active" in update_data and not update_data["is_active"]:
            raise AppException(
                "Cannot deactivate the owner of a clan",
                status_code=400,
            )

    if "role" in update_data and update_data["role"] not in ASSIGNABLE_CLAN_ROLES:
        raise AppException(
            "Owner role can only be assigned during clan creation",
            status_code=400,
        )

    if "linked_member_id" in update_data:
        await _validate_linked_member(
            db,
            clan_id,
            update_data["linked_member_id"],
            user_id=user_id,
        )

    if "role" in update_data:
        cm.role = update_data["role"]
    if "linked_member_id" in update_data:
        cm.linked_member_id = update_data["linked_member_id"]
    if "is_active" in update_data:
        cm.is_active = update_data["is_active"]

    db.add(cm)
    await db.flush()
    await db.refresh(cm)
    await db.commit()
    return cm


async def remove_clan_member(
    db: AsyncSession, clan_id: UUID, user_id: UUID
) -> None:
    cm = await clan_member_repo.get_by_clan_and_user(db, clan_id, user_id)
    if not cm:
        raise AppException("Clan membership not found", status_code=404)
    if cm.role == CLAN_OWNER_ROLE:
        raise AppException("Cannot remove the owner of a clan", status_code=400)
    await db.delete(cm)
    await db.flush()
    await db.commit()
