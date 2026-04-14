from typing import Protocol
from uuid import UUID

from app.core.models.identity import (
    AdminClanListItem,
    AdminUserListItem,
    ClanMembershipRecord,
    ClanRecord,
    CreateClan,
    CreateClanMembership,
    CreateUser,
    UpdateClan,
    UpdateClanMembership,
    UpdateUser,
    UserRecord,
)


class UserRepositoryPort(Protocol):
    async def get(self, user_id: UUID) -> UserRecord | None:
        ...

    async def get_by_phone(self, phone_number: str) -> UserRecord | None:
        ...

    async def get_system_admin(self) -> UserRecord | None:
        ...

    async def create(self, data: CreateUser) -> UserRecord:
        ...

    async def update(self, user_id: UUID, data: UpdateUser) -> UserRecord:
        ...

    async def list(
        self, *, skip: int = 0, limit: int = 100, search: str | None = None
    ) -> list[AdminUserListItem]:
        ...

    async def count(self) -> int:
        ...

    async def count_active(self) -> int:
        ...

    async def count_filtered(self, *, search: str | None = None) -> int:
        ...


class ClanRepositoryPort(Protocol):
    async def get(self, clan_id: UUID) -> ClanRecord | None:
        ...

    async def list_for_user(self, user_id: UUID) -> list[ClanRecord]:
        ...

    async def list(
        self, *, skip: int = 0, limit: int = 100, search: str | None = None
    ) -> list[AdminClanListItem]:
        ...

    async def get_admin_view(self, clan_id: UUID) -> AdminClanListItem | None:
        ...

    async def create(self, data: CreateClan) -> ClanRecord:
        ...

    async def update(self, clan_id: UUID, data: UpdateClan) -> ClanRecord:
        ...

    async def delete(self, clan_id: UUID) -> bool:
        ...

    async def count(self) -> int:
        ...

    async def count_filtered(self, *, search: str | None = None) -> int:
        ...


class ClanMembershipRepositoryPort(Protocol):
    async def get_by_clan_and_user(
        self, clan_id: UUID, user_id: UUID
    ) -> ClanMembershipRecord | None:
        ...

    async def list_for_user(self, user_id: UUID) -> list[ClanMembershipRecord]:
        ...

    async def list_for_clan(self, clan_id: UUID) -> list[ClanMembershipRecord]:
        ...

    async def get_by_linked_person(
        self, clan_id: UUID, person_id: UUID
    ) -> ClanMembershipRecord | None:
        ...

    async def create(self, data: CreateClanMembership) -> ClanMembershipRecord:
        ...

    async def update(
        self, clan_id: UUID, user_id: UUID, data: UpdateClanMembership
    ) -> ClanMembershipRecord:
        ...

    async def delete(self, clan_id: UUID, user_id: UUID) -> bool:
        ...

    async def count_active(self) -> int:
        ...
