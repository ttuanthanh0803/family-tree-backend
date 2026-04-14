from __future__ import annotations

from datetime import date
from typing import Protocol
from uuid import UUID

from app.core.models.graphs import FamilyEventsSummary, GraphSnapshot, StatsSummary


class GraphQueryPort(Protocol):
    async def get_lineage(
        self, root_person_id: UUID, viewer_clan_id: UUID
    ) -> GraphSnapshot | None:
        ...

    async def get_ancestors(
        self, root_person_id: UUID, viewer_clan_id: UUID, max_depth: int
    ) -> GraphSnapshot | None:
        ...

    async def get_network(
        self, root_person_id: UUID, viewer_clan_id: UUID, max_depth: int
    ) -> GraphSnapshot | None:
        ...

    async def get_clan_tree(self, clan_id: UUID) -> GraphSnapshot | None:
        ...

    async def get_family_view(
        self,
        person_id: UUID,
        viewer_clan_id: UUID,
        ancestor_depth: int,
        descendant_depth: int,
    ) -> GraphSnapshot | None:
        ...

    async def can_view_person(self, person_id: UUID, viewer_clan_id: UUID) -> bool:
        ...

    async def get_stats(self, clan_id: UUID) -> StatsSummary:
        ...

    async def get_events(self, clan_id: UUID, today: date) -> FamilyEventsSummary:
        ...
