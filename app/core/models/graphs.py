from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from uuid import UUID

from app.core.models.kinships import KinshipRecord
from app.core.models.persons import PersonRecord


@dataclass(slots=True)
class GraphSnapshot:
    root_person_id: UUID
    persons: list[PersonRecord] = field(default_factory=list)
    kinships: list[KinshipRecord] = field(default_factory=list)


@dataclass(slots=True)
class GenerationStatRecord:
    gen: int
    count: int


@dataclass(slots=True)
class StatsSummary:
    total: int
    male: int
    female: int
    other: int
    deceased: int
    living: int
    daughters_in_law: int
    sons_in_law: int
    first_born: int
    generation_breakdown: list[GenerationStatRecord] = field(default_factory=list)


@dataclass(slots=True)
class EventPersonRecord:
    id: UUID
    full_name: str
    birth_year: int | None
    birth_month: int | None
    birth_day: int | None
    death_year: int | None
    death_month: int | None
    death_day: int | None
    death_month_lunar: int | None
    death_day_lunar: int | None
    is_deceased: bool


@dataclass(slots=True)
class FamilyEventsSummary:
    upcoming_birthdays: list[EventPersonRecord] = field(default_factory=list)
    upcoming_death_anniversaries: list[EventPersonRecord] = field(default_factory=list)


@dataclass(slots=True)
class FamilyEventsQuery:
    clan_id: UUID
    today: date
