from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.lunar import compute_lunar_death_date
from app.core.security import get_password_hash
from app.exceptions import MemberNotFoundException, PhoneAlreadyRegisteredException
from app.models.clan_member import ClanMember
from app.models.member import Member
from app.models.user import User
from app.repositories.member import member_repo
from app.repositories.user import user_repo
from app.schemas.member import MemberCreate, MemberUpdate


async def get_member(db: AsyncSession, member_id: UUID, clan_id: UUID) -> Member:
    member = await member_repo.get_by_clan(db, member_id, clan_id)
    if not member:
        raise MemberNotFoundException()
    return member


async def get_members(
    db: AsyncSession, clan_id: UUID, skip: int = 0, limit: int = 100
) -> list[Member]:
    return await member_repo.get_multi_by_clan(db, clan_id, skip=skip, limit=limit)


async def _check_phone_conflict(
    db: AsyncSession,
    phone_number: str,
    member_name: str,
    clan_id: UUID,
    exclude_id: UUID | None = None,
) -> None:
    existing = await member_repo.get_by_phone_in_clan(db, phone_number, clan_id)
    if not existing or (exclude_id and existing.id == exclude_id):
        return

    if existing.full_name.lower() == member_name.lower():
        raise PhoneAlreadyRegisteredException(
            f"Số điện thoại {phone_number} đã được đăng ký cho người khác. "
            f"Hãy xác nhận đây là thành viên mà bạn muốn thêm vào."
        )
    raise PhoneAlreadyRegisteredException(
        f"Số điện thoại {phone_number} đã được đăng ký cho thành viên "
        f"[{existing.full_name}]."
    )


async def _auto_link_user(
    db: AsyncSession, member: Member, clan_id: UUID
) -> None:
    """Auto-create or link user account when member has a phone number."""
    if not member.phone_number:
        return

    existing_user = await user_repo.get_by_phone(db, member.phone_number)

    if not existing_user:
        new_user = User(
            phone_number=member.phone_number,
            hashed_password=get_password_hash(member.phone_number),
            full_name=member.full_name,
            must_change_password=True,
        )
        db.add(new_user)
        await db.flush()
        await db.refresh(new_user)
        existing_user = new_user

    from app.repositories.clan_member import clan_member_repo

    cm = await clan_member_repo.get_by_clan_and_user(db, clan_id, existing_user.id)
    if not cm:
        cm = ClanMember(
            clan_id=clan_id,
            user_id=existing_user.id,
            role="viewer",
            linked_member_id=member.id,
        )
        db.add(cm)
    elif cm.linked_member_id is None:
        cm.linked_member_id = member.id
        db.add(cm)


def _set_lunar_dates(member: Member) -> None:
    m_lunar, d_lunar = compute_lunar_death_date(
        member.death_year, member.death_month, member.death_day
    )
    member.death_month_lunar = m_lunar
    member.death_day_lunar = d_lunar


async def create_member(
    db: AsyncSession, member_in: MemberCreate, clan_id: UUID
) -> Member:
    if member_in.phone_number:
        await _check_phone_conflict(
            db, member_in.phone_number, member_in.full_name, clan_id
        )

    new_member = await member_repo.create_for_clan(db, member_in, clan_id)
    _set_lunar_dates(new_member)
    await _auto_link_user(db, new_member, clan_id)
    await db.commit()
    return new_member


async def update_member(
    db: AsyncSession, member_id: UUID, member_in: MemberUpdate, clan_id: UUID
) -> Member:
    member = await member_repo.get_by_clan(db, member_id, clan_id)
    if not member:
        raise MemberNotFoundException()

    if member_in.phone_number and member_in.phone_number != member.phone_number:
        await _check_phone_conflict(
            db,
            member_in.phone_number,
            member_in.full_name or member.full_name,
            clan_id,
            exclude_id=member_id,
        )

    update_data = member_in.model_dump(exclude_unset=True)
    death_fields_changed = any(
        k in update_data for k in ("death_year", "death_month", "death_day")
    )

    updated_member = await member_repo.update(db, db_obj=member, obj_in=member_in)

    if death_fields_changed:
        _set_lunar_dates(updated_member)

    await db.commit()
    return updated_member


async def delete_member(db: AsyncSession, member_id: UUID, clan_id: UUID) -> None:
    success = await member_repo.delete_by_clan(db, member_id, clan_id)
    if not success:
        raise MemberNotFoundException()
    await db.commit()
