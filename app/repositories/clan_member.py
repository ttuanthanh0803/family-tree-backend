from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.clan_member import ClanMember
from app.repositories.base import BaseRepository
from app.schemas.clan_member import ClanMemberCreate, ClanMemberUpdate


class ClanMemberRepository(
    BaseRepository[ClanMember, ClanMemberCreate, ClanMemberUpdate]
):
    async def get_by_clan_and_user(
        self, db: AsyncSession, clan_id: UUID, user_id: UUID
    ) -> ClanMember | None:
        result = await db.execute(
            select(ClanMember).where(
                and_(
                    ClanMember.clan_id == clan_id,
                    ClanMember.user_id == user_id,
                )
            )
        )
        return result.scalars().first()

    async def get_members_of_clan(
        self, db: AsyncSession, clan_id: UUID
    ) -> list[ClanMember]:
        result = await db.execute(
            select(ClanMember).where(ClanMember.clan_id == clan_id)
        )
        return list(result.scalars().all())

    async def get_clans_of_user(
        self, db: AsyncSession, user_id: UUID
    ) -> list[ClanMember]:
        result = await db.execute(
            select(ClanMember).where(
                ClanMember.user_id == user_id,
                ClanMember.is_active == True,  # noqa: E712
            )
        )
        return list(result.scalars().all())

    async def get_by_linked_member(
        self, db: AsyncSession, clan_id: UUID, member_id: UUID
    ) -> ClanMember | None:
        result = await db.execute(
            select(ClanMember).where(
                and_(
                    ClanMember.clan_id == clan_id,
                    ClanMember.linked_member_id == member_id,
                )
            )
        )
        return result.scalars().first()


clan_member_repo = ClanMemberRepository(ClanMember)
