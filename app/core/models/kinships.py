from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class KinshipRecord:
    id: UUID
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
class CreateKinship:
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
class UpdateKinship:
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
