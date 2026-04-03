from uuid import UUID

from pydantic import BaseModel, ConfigDict


class EventMember(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    birth_year: int | None = None
    birth_month: int | None = None
    birth_day: int | None = None
    death_year: int | None = None
    death_month: int | None = None
    death_day: int | None = None
    death_month_lunar: int | None = None
    death_day_lunar: int | None = None
    is_deceased: bool


class EventsResponse(BaseModel):
    upcoming_birthdays: list[EventMember]
    upcoming_death_anniversaries: list[EventMember]
