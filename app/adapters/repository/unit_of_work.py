from arangoasync.database import StandardDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.repository.arango_custom_events import ArangoCustomEventRepository
from app.adapters.repository.arango_data_transfer import ArangoDataTransferRepository
from app.adapters.repository.arango_graph_queries import ArangoGraphQueryRepository
from app.adapters.repository.arango_kinships import ArangoKinshipRepository
from app.adapters.repository.arango_merge_candidates import (
    ArangoMergeReviewRepository,
)
from app.adapters.repository.arango_persons import ArangoPersonRepository
from app.adapters.repository.identity import (
    SqlAlchemyClanMembershipRepository,
    SqlAlchemyClanRepository,
    SqlAlchemyUserRepository,
)
from app.adapters.repository.notifications import SqlAlchemyNotificationRepository
from app.core.ports.unit_of_work import UnitOfWorkPort


class SqlAlchemyUnitOfWork(UnitOfWorkPort):
    def __init__(self, session: AsyncSession, graph_db: StandardDatabase):
        self._session = session
        self.users = SqlAlchemyUserRepository(session)
        self.clans = SqlAlchemyClanRepository(session)
        self.clan_members = SqlAlchemyClanMembershipRepository(session)
        self.persons = ArangoPersonRepository(graph_db)
        self.kinships = ArangoKinshipRepository(graph_db)
        self.notifications = SqlAlchemyNotificationRepository(session)
        self.graph_queries = ArangoGraphQueryRepository(graph_db)
        self.merge_candidates = ArangoMergeReviewRepository(graph_db)
        self.custom_events = ArangoCustomEventRepository(graph_db)
        self.data_transfer = ArangoDataTransferRepository(graph_db)

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()


__all__ = ["SqlAlchemyUnitOfWork"]
