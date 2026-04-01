from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from db.models.relationship import Relationship
from schemas.relationship_schema import RelationshipCreate, RelationshipUpdate

async def get_relationship(db: AsyncSession, relationship_id: UUID) -> Relationship | None:
    result = await db.execute(select(Relationship).filter(Relationship.id == relationship_id))
    return result.scalars().first()

async def get_relationships(db: AsyncSession, skip: int = 0, limit: int = 100) -> list[Relationship]:
    result = await db.execute(select(Relationship).offset(skip).limit(limit))
    return list(result.scalars().all())

async def create_relationship(db: AsyncSession, obj_in: RelationshipCreate) -> Relationship:
    db_obj = Relationship(**obj_in.model_dump())
    db.add(db_obj)
    await db.commit()
    await db.refresh(db_obj)
    return db_obj

async def update_relationship(db: AsyncSession, db_obj: Relationship, obj_in: RelationshipUpdate) -> Relationship:
    update_data = obj_in.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(db_obj, field, value)

    db.add(db_obj)
    await db.commit()
    await db.refresh(db_obj)
    return db_obj

async def delete_relationship(db: AsyncSession, relationship_id: UUID) -> bool:
    db_obj = await get_relationship(db, relationship_id)
    if not db_obj:
        return False
    await db.delete(db_obj)
    await db.commit()
    return True
