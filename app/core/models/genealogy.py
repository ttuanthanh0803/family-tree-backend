from dataclasses import dataclass, field
from datetime import date, datetime
from uuid import UUID


@dataclass(slots=True)
class MemberRecord:
    id: UUID
    clan_id: UUID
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


@dataclass(slots=True)
class CreateMember:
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


@dataclass(slots=True)
class UpdateMember:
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


@dataclass(slots=True)
class RelationshipRecord:
    id: UUID
    clan_id: UUID
    type: str
    person_a_id: UUID
    person_b_id: UUID
    note: str | None
    event_year: int | None
    event_month: int | None
    event_day: int | None
    end_year: int | None
    end_month: int | None
    end_day: int | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True)
class CreateRelationship:
    type: str
    person_a_id: UUID
    person_b_id: UUID
    note: str | None = None
    event_year: int | None = None
    event_month: int | None = None
    event_day: int | None = None
    end_year: int | None = None
    end_month: int | None = None
    end_day: int | None = None
    is_active: bool = True


@dataclass(slots=True)
class UpdateRelationship:
    type: str | None = None
    note: str | None = None
    event_year: int | None = None
    event_month: int | None = None
    event_day: int | None = None
    end_year: int | None = None
    end_month: int | None = None
    end_day: int | None = None
    is_active: bool | None = None
    fields_set: set[str] = field(default_factory=set)


@dataclass(slots=True)
class TreeSnapshot:
    root_id: UUID
    members: list[MemberRecord] = field(default_factory=list)
    relationships: list[RelationshipRecord] = field(default_factory=list)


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
class EventMemberRecord:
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
    upcoming_birthdays: list[EventMemberRecord] = field(default_factory=list)
    upcoming_death_anniversaries: list[EventMemberRecord] = field(default_factory=list)


@dataclass(slots=True)
class FamilyEventsQuery:
    clan_id: UUID
    today: date
