from typing import Protocol

from app.core.ports.custom_events import CustomEventRepositoryPort
from app.core.ports.data_transfer import DataTransferPort
from app.core.ports.genealogy import (
    GenealogyReadPort,
    MemberRepositoryPort,
    RelationshipRepositoryPort,
)
from app.core.ports.identity import (
    ClanMembershipRepositoryPort,
    ClanRepositoryPort,
    UserRepositoryPort,
)
from app.core.ports.notifications import NotificationRepositoryPort


class UnitOfWorkPort(Protocol):
    users: UserRepositoryPort
    clans: ClanRepositoryPort
    clan_members: ClanMembershipRepositoryPort
    members: MemberRepositoryPort
    relationships: RelationshipRepositoryPort
    notifications: NotificationRepositoryPort
    genealogy_reads: GenealogyReadPort
    custom_events: CustomEventRepositoryPort
    data_transfer: DataTransferPort

    async def commit(self) -> None:
        ...

    async def rollback(self) -> None:
        ...
