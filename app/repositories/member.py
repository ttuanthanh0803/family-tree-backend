from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.member import Member
from app.repositories.base import ClanScopedRepository
from app.schemas.member import MemberCreate, MemberUpdate

MAX_SEARCH_RESULTS = 10


class MemberRepository(ClanScopedRepository[Member, MemberCreate, MemberUpdate]):
    async def get_by_phone_in_clan(
        self, db: AsyncSession, phone_number: str, clan_id: UUID
    ) -> Member | None:
        result = await db.execute(
            select(Member).filter(
                and_(
                    Member.phone_number == phone_number,
                    Member.clan_id == clan_id,
                )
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
        order_by=None,
    ) -> list[Member]:
        return await super().get_multi_by_clan(
            db, clan_id, skip=skip, limit=limit, order_by=order_by or Member.created_at
        )

    async def search_by_name(
        self,
        db: AsyncSession,
        clan_id: UUID,
        query: str,
        limit: int = MAX_SEARCH_RESULTS,
    ) -> list[Member]:
        stmt = (
            select(Member)
            .filter(
                Member.clan_id == clan_id,
                func.lower(Member.full_name).contains(query.lower()),
            )
            .order_by(Member.full_name)
            .limit(limit)
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())


member_repo = MemberRepository(Member)
