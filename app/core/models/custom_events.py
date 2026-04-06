from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class CustomEventRecord:
    id: UUID
    clan_id: UUID
    title: str
    description: str | None
    event_type: str
    event_year: int | None
    event_month: int | None
    event_day: int | None
    is_recurring: bool
    created_by: UUID | None
    member_ids: list[UUID] = field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(slots=True)
class CreateCustomEvent:
    title: str
    description: str | None = None
    event_type: str = "custom"
    event_year: int | None = None
    event_month: int | None = None
    event_day: int | None = None
    is_recurring: bool = False
    member_ids: list[UUID] = field(default_factory=list)


@dataclass(slots=True)
class UpdateCustomEvent:
    title: str | None = None
    description: str | None = None
    event_type: str | None = None
    event_year: int | None = None
    event_month: int | None = None
    event_day: int | None = None
    is_recurring: bool | None = None
    member_ids: list[UUID] | None = None
    fields_set: set[str] = field(default_factory=set)
