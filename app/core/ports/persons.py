from __future__ import annotations

from typing import Protocol
from uuid import UUID

from app.core.models.persons import CreatePerson, PersonRecord, UpdatePerson


class PersonRepositoryPort(Protocol):
    async def get(self, person_id: UUID, viewer_clan_id: UUID) -> PersonRecord | None:
        ...

    async def list(
        self,
        clan_id: UUID,
        *,
        skip: int = 0,
        limit: int = 100,
        search: str | None = None,
    ) -> list[PersonRecord]:
        ...

    async def search_visible(
        self,
        clan_id: UUID,
        *,
        query: str | None = None,
        anchor_person_id: UUID | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[PersonRecord]:
        ...

    async def get_by_phone(self, phone_number: str) -> PersonRecord | None:
        ...

    async def find_similar(
        self,
        *,
        full_name: str,
        birth_year: int | None,
        exclude_person_id: UUID | None = None,
    ) -> list[PersonRecord]:
        ...

    async def get_existing_ids(self, clan_id: UUID, person_ids: list[UUID]) -> set[UUID]:
        ...

    async def has_affiliation(self, person_id: UUID, clan_id: UUID) -> bool:
        ...

    async def ensure_affiliation(
        self,
        person_id: UUID,
        clan_id: UUID,
        *,
        kind: str,
        is_primary: bool = False,
    ) -> PersonRecord:
        ...

    async def create(self, data: CreatePerson) -> PersonRecord:
        ...

    async def update(
        self, person_id: UUID, viewer_clan_id: UUID, data: UpdatePerson
    ) -> PersonRecord:
        ...

    async def delete(self, person_id: UUID, viewer_clan_id: UUID) -> bool:
        ...
