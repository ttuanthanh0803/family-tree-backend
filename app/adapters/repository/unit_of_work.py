from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.repository.custom_events import SqlAlchemyCustomEventRepository
from app.adapters.repository.data_transfer import SqlAlchemyDataTransferRepository
from app.adapters.repository.genealogy import (
    SqlAlchemyGenealogyReadRepository,
    SqlAlchemyMemberRepository,
    SqlAlchemyRelationshipRepository,
)
from app.adapters.repository.identity import (
    SqlAlchemyClanMembershipRepository,
    SqlAlchemyClanRepository,
    SqlAlchemyUserRepository,
)
from app.adapters.repository.notifications import SqlAlchemyNotificationRepository
from app.core.ports.unit_of_work import UnitOfWorkPort


class SqlAlchemyUnitOfWork(UnitOfWorkPort):
    def __init__(self, session: AsyncSession):
        self._session = session
        self.users = SqlAlchemyUserRepository(session)
        self.clans = SqlAlchemyClanRepository(session)
        self.clan_members = SqlAlchemyClanMembershipRepository(session)
        self.members = SqlAlchemyMemberRepository(session)
        self.relationships = SqlAlchemyRelationshipRepository(session)
        self.notifications = SqlAlchemyNotificationRepository(session)
        self.genealogy_reads = SqlAlchemyGenealogyReadRepository(session)
        self.custom_events = SqlAlchemyCustomEventRepository(session)
        self.data_transfer = SqlAlchemyDataTransferRepository(session)

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()


__all__ = ["SqlAlchemyUnitOfWork"]
