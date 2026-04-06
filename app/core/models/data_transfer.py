from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class ImportedMemberRecord:
    id: UUID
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
class ImportedRelationshipRecord:
    id: UUID | None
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
class ImportDataset:
    version: int
    persons: list[ImportedMemberRecord] = field(default_factory=list)
    relationships: list[ImportedRelationshipRecord] = field(default_factory=list)


@dataclass(slots=True)
class ExportDataset:
    version: int
    timestamp: datetime
    persons: list[ImportedMemberRecord] = field(default_factory=list)
    relationships: list[ImportedRelationshipRecord] = field(default_factory=list)
