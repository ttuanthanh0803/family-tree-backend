from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class PersonAffiliationRecord:
    clan_id: UUID
    kind: str
    is_primary: bool


@dataclass(slots=True)
class PersonRecord:
    id: UUID
    full_name: str
    gender: str
    birth_year: int | None
    birth_month: int | None
    birth_day: int | None
    death_year: int | None
    death_month: int | None
    death_day: int | None
    death_month_lunar: int | None
    death_day_lunar: int | None
    is_deceased: bool
    is_in_law: bool
    birth_order: int | None
    generation: int | None
    other_names: str | None
    avatar_url: str | None
    note: str | None
    phone_number: str | None
    occupation: str | None
    current_residence: str | None
    created_at: datetime
    updated_at: datetime
    affiliations: list[PersonAffiliationRecord] = field(default_factory=list)
    can_edit: bool = False


@dataclass(slots=True)
class CreatePerson:
    clan_id: UUID
    full_name: str
    gender: str
    birth_year: int | None = None
    birth_month: int | None = None
    birth_day: int | None = None
    death_year: int | None = None
    death_month: int | None = None
    death_day: int | None = None
    death_month_lunar: int | None = None
    death_day_lunar: int | None = None
    is_deceased: bool = False
    is_in_law: bool = False
    birth_order: int | None = None
    generation: int | None = None
    other_names: str | None = None
    avatar_url: str | None = None
    note: str | None = None
    phone_number: str | None = None
    occupation: str | None = None
    current_residence: str | None = None
    affiliation_kind: str = "blood_descendant"
    is_primary: bool = True


@dataclass(slots=True)
class UpdatePerson:
    full_name: str | None = None
    gender: str | None = None
    birth_year: int | None = None
    birth_month: int | None = None
    birth_day: int | None = None
    death_year: int | None = None
    death_month: int | None = None
    death_day: int | None = None
    death_month_lunar: int | None = None
    death_day_lunar: int | None = None
    is_deceased: bool | None = None
    is_in_law: bool | None = None
    birth_order: int | None = None
    generation: int | None = None
    other_names: str | None = None
    avatar_url: str | None = None
    note: str | None = None
    phone_number: str | None = None
    occupation: str | None = None
    current_residence: str | None = None
    fields_set: set[str] = field(default_factory=set)
