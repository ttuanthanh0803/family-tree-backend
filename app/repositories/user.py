from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.base import BaseRepository
from app.schemas.user import UserCreate, UserSelfUpdate


class UserRepository(BaseRepository[User, UserCreate, UserSelfUpdate]):
    async def get_by_phone(
        self, db: AsyncSession, phone_number: str
    ) -> User | None:
        result = await db.execute(
            select(User).filter(User.phone_number == phone_number)
        )
        return result.scalars().first()

    async def count(self, db: AsyncSession) -> int:
        result = await db.execute(select(func.count(User.id)))
        return result.scalar_one()

    async def create_from_dict(
        self, db: AsyncSession, user_data: dict[str, Any]
    ) -> User:
        db_obj = User(**user_data)
        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)
        return db_obj

    async def update_from_dict(
        self, db: AsyncSession, user: User, update_data: dict[str, Any]
    ) -> User:
        for field, value in update_data.items():
            setattr(user, field, value)
        db.add(user)
        await db.flush()
        await db.refresh(user)
        return user


user_repo = UserRepository(User)
