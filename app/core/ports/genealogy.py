from datetime import date
from typing import Protocol
from uuid import UUID

from app.core.models.genealogy import (
    CreateMember,
    CreateRelationship,
    FamilyEventsSummary,
    MemberRecord,
    RelationshipRecord,
    StatsSummary,
    TreeSnapshot,
    UpdateMember,
    UpdateRelationship,
)


class MemberRepositoryPort(Protocol):
    async def get(self, member_id: UUID, clan_id: UUID) -> MemberRecord | None:
        ...

    async def list(
        self, clan_id: UUID, *, skip: int = 0, limit: int = 100
    ) -> list[MemberRecord]:
        ...

    async def get_by_phone(
        self, phone_number: str, clan_id: UUID
    ) -> MemberRecord | None:
        ...

    async def create(self, clan_id: UUID, data: CreateMember) -> MemberRecord:
        ...

    async def update(
        self, member_id: UUID, clan_id: UUID, data: UpdateMember
    ) -> MemberRecord:
        ...

    async def delete(self, member_id: UUID, clan_id: UUID) -> bool:
        ...


class RelationshipRepositoryPort(Protocol):
    async def get(
        self, relationship_id: UUID, clan_id: UUID
    ) -> RelationshipRecord | None:
        ...

    async def list(
        self, clan_id: UUID, *, skip: int = 0, limit: int = 100
    ) -> list[RelationshipRecord]:
        ...

    async def find_duplicate(
        self, clan_id: UUID, data: CreateRelationship
    ) -> RelationshipRecord | None:
        ...

    async def create(
        self, clan_id: UUID, data: CreateRelationship
    ) -> RelationshipRecord:
        ...

    async def update(
        self, relationship_id: UUID, clan_id: UUID, data: UpdateRelationship
    ) -> RelationshipRecord:
        ...

    async def delete(self, relationship_id: UUID, clan_id: UUID) -> bool:
        ...


class GenealogyReadPort(Protocol):
    async def get_tree(self, root_id: UUID, clan_id: UUID) -> TreeSnapshot | None:
        ...

    async def get_ancestors(
        self, root_id: UUID, clan_id: UUID, max_depth: int
    ) -> TreeSnapshot | None:
        ...

    async def get_network(
        self, root_id: UUID, clan_id: UUID, max_depth: int
    ) -> TreeSnapshot | None:
        ...

    async def get_stats(self, clan_id: UUID) -> StatsSummary:
        ...

    async def get_events(self, clan_id: UUID, today: date) -> FamilyEventsSummary:
        ...
