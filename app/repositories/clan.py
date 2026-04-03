from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.clan import Clan
from app.models.clan_member import ClanMember
from app.repositories.base import BaseRepository
from app.schemas.clan import ClanCreate, ClanUpdate


class ClanRepository(BaseRepository[Clan, ClanCreate, ClanUpdate]):
    async def get_clans_for_user(
        self, db: AsyncSession, user_id: UUID
    ) -> list[Clan]:
        stmt = (
            select(Clan)
            .join(ClanMember, ClanMember.clan_id == Clan.id)
            .where(ClanMember.user_id == user_id, ClanMember.is_active == True)  # noqa: E712
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())


clan_repo = ClanRepository(Clan)
