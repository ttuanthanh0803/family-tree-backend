from typing import Any, Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.base import BaseModel as DBBaseModel

ModelT = TypeVar("ModelT", bound=DBBaseModel)
CreateSchemaT = TypeVar("CreateSchemaT", bound=BaseModel)
UpdateSchemaT = TypeVar("UpdateSchemaT", bound=BaseModel)


class BaseRepository(Generic[ModelT, CreateSchemaT, UpdateSchemaT]):
    def __init__(self, model: type[ModelT]):
        self.model = model

    async def get(self, db: AsyncSession, id: UUID) -> ModelT | None:
        result = await db.execute(select(self.model).filter(self.model.id == id))
        return result.scalars().first()

    async def get_multi(
        self,
        db: AsyncSession,
        *,
        skip: int = 0,
        limit: int = 100,
        order_by: Any = None,
    ) -> list[ModelT]:
        stmt = select(self.model)
        if order_by is not None:
            stmt = stmt.order_by(order_by)
        result = await db.execute(stmt.offset(skip).limit(limit))
        return list(result.scalars().all())

    async def create(self, db: AsyncSession, obj_in: CreateSchemaT) -> ModelT:
        db_obj = self.model(**obj_in.model_dump())
        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)
        return db_obj

    async def update(
        self, db: AsyncSession, db_obj: ModelT, obj_in: UpdateSchemaT
    ) -> ModelT:
        update_data = obj_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)
        return db_obj

    async def delete(self, db: AsyncSession, id: UUID) -> bool:
        obj = await self.get(db, id)
        if not obj:
            return False
        await db.delete(obj)
        await db.flush()
        return True


class ClanScopedRepository(BaseRepository[ModelT, CreateSchemaT, UpdateSchemaT]):
    """Repository that scopes all queries to a specific clan."""

    async def get_by_clan(
        self, db: AsyncSession, id: UUID, clan_id: UUID
    ) -> ModelT | None:
        result = await db.execute(
            select(self.model).filter(
                self.model.id == id, self.model.clan_id == clan_id
            )
        )
        return result.scalars().first()

    async def get_multi_by_clan(
        self,
        db: AsyncSession,
        clan_id: UUID,
        *,
        skip: int = 0,
        limit: int = 100,
        order_by: Any = None,
    ) -> list[ModelT]:
        stmt = select(self.model).filter(self.model.clan_id == clan_id)
        if order_by is not None:
            stmt = stmt.order_by(order_by)
        result = await db.execute(stmt.offset(skip).limit(limit))
        return list(result.scalars().all())

    async def create_for_clan(
        self, db: AsyncSession, obj_in: CreateSchemaT, clan_id: UUID
    ) -> ModelT:
        data = obj_in.model_dump()
        data["clan_id"] = clan_id
        db_obj = self.model(**data)
        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)
        return db_obj

    async def delete_by_clan(
        self, db: AsyncSession, id: UUID, clan_id: UUID
    ) -> bool:
        obj = await self.get_by_clan(db, id, clan_id)
        if not obj:
            return False
        await db.delete(obj)
        await db.flush()
        return True
