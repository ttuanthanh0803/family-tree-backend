from __future__ import annotations

from typing import Protocol
from uuid import UUID

from app.core.models.custom_events import (
    CreateCustomEvent,
    CustomEventRecord,
    UpdateCustomEvent,
)


class CustomEventRepositoryPort(Protocol):
    async def list(
        self, clan_id: UUID, *, skip: int = 0, limit: int = 100
    ) -> list[CustomEventRecord]:
        ...

    async def get(self, event_id: UUID, clan_id: UUID) -> CustomEventRecord | None:
        ...

    async def get_existing_person_ids(
        self, clan_id: UUID, person_ids: list[UUID]
    ) -> set[UUID]:
        ...

    async def create(
        self,
        clan_id: UUID,
        created_by: UUID | None,
        data: CreateCustomEvent,
    ) -> CustomEventRecord:
        ...

    async def update(
        self,
        event_id: UUID,
        clan_id: UUID,
        data: UpdateCustomEvent,
    ) -> CustomEventRecord:
        ...

    async def delete(self, event_id: UUID, clan_id: UUID) -> bool:
        ...
