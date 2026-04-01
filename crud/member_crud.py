from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from db.models.member import Member
from schemas.member_schema import MemberCreate, MemberUpdate


async def get_member_by_phone(db: AsyncSession, phone_number: str) -> Member | None:
    result = await db.execute(
        select(Member).filter(Member.phone_number == phone_number)
    )
    return result.scalars().first()


async def get_member(db: AsyncSession, member_id: UUID) -> Member | None:
    result = await db.execute(select(Member).filter(Member.id == member_id))
    return result.scalars().first()


async def get_members(
    db: AsyncSession, skip: int = 0, limit: int = 100
) -> list[Member]:
    result = await db.execute(select(Member).offset(skip).limit(limit))
    return list(result.scalars().all())


async def create_member(db: AsyncSession, obj_in: MemberCreate) -> Member:
    db_obj = Member(**obj_in.model_dump())
    db.add(db_obj)
    await db.commit()
    await db.refresh(db_obj)
    return db_obj


async def update_member(
    db: AsyncSession, db_obj: Member, obj_in: MemberUpdate
) -> Member:
    update_data = obj_in.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(db_obj, field, value)

    db.add(db_obj)
    await db.commit()
    await db.refresh(db_obj)
    return db_obj


async def delete_member(db: AsyncSession, member_id: UUID) -> bool:
    db_obj = await get_member(db, member_id)
    if not db_obj:
        return False
    await db.delete(db_obj)
    await db.commit()
    return True
