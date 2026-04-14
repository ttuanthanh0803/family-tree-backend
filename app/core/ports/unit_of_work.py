from typing import Protocol

from app.core.ports.custom_events import CustomEventRepositoryPort
from app.core.ports.data_transfer import DataTransferPort
from app.core.ports.graph_queries import GraphQueryPort
from app.core.ports.identity import (
    ClanMembershipRepositoryPort,
    ClanRepositoryPort,
    UserRepositoryPort,
)
from app.core.ports.kinships import KinshipRepositoryPort
from app.core.ports.merge_review import MergeReviewPort
from app.core.ports.notifications import NotificationRepositoryPort
from app.core.ports.persons import PersonRepositoryPort


class UnitOfWorkPort(Protocol):
    users: UserRepositoryPort
    clans: ClanRepositoryPort
    clan_members: ClanMembershipRepositoryPort
    persons: PersonRepositoryPort
    kinships: KinshipRepositoryPort
    notifications: NotificationRepositoryPort
    graph_queries: GraphQueryPort
    merge_candidates: MergeReviewPort
    custom_events: CustomEventRepositoryPort
    data_transfer: DataTransferPort

    async def commit(self) -> None:
        ...

    async def rollback(self) -> None:
        ...
