from __future__ import annotations

from typing import Protocol
from uuid import UUID

from app.core.models.kinships import CreateKinship, KinshipRecord, UpdateKinship


class KinshipRepositoryPort(Protocol):
    async def get(
        self, kinship_id: UUID, viewer_clan_id: UUID
    ) -> KinshipRecord | None:
        ...

    async def find_duplicate(
        self, viewer_clan_id: UUID, data: CreateKinship
    ) -> KinshipRecord | None:
        ...

    async def create(
        self, viewer_clan_id: UUID, data: CreateKinship
    ) -> KinshipRecord:
        ...

    async def update(
        self,
        kinship_id: UUID,
        viewer_clan_id: UUID,
        data: UpdateKinship,
    ) -> KinshipRecord:
        ...

    async def delete(self, kinship_id: UUID, viewer_clan_id: UUID) -> bool:
        ...
