from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _validate_person_ids(person_ids: list[UUID]) -> list[UUID]:
    if len(person_ids) != len(set(person_ids)):
        raise ValueError("person_ids must not contain duplicates")
    return person_ids


class CustomEventBase(BaseModel):
    title: str
    description: str | None = None
    event_type: str = "custom"

    event_year: int | None = None
    event_month: int | None = Field(default=None, ge=1, le=12)
    event_day: int | None = Field(default=None, ge=1, le=31)

    is_recurring: bool = False
    person_ids: list[UUID] = Field(default_factory=list)

    @field_validator("person_ids")
    @classmethod
    def validate_person_ids(cls, value: list[UUID]) -> list[UUID]:
        return _validate_person_ids(value)


class CustomEventCreate(CustomEventBase):
    pass


class CustomEventUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    event_type: str | None = None

    event_year: int | None = None
    event_month: int | None = Field(default=None, ge=1, le=12)
    event_day: int | None = Field(default=None, ge=1, le=31)

    is_recurring: bool | None = None
    person_ids: list[UUID] | None = None

    @field_validator("person_ids")
    @classmethod
    def validate_person_ids(cls, value: list[UUID] | None) -> list[UUID] | None:
        if value is None:
            return value
        return _validate_person_ids(value)


class CustomEventResponse(BaseModel):
    id: UUID
    clan_id: UUID
    title: str
    description: str | None = None
    event_type: str

    event_year: int | None = None
    event_month: int | None = None
    event_day: int | None = None

    is_recurring: bool
    created_by: UUID | None = None
    person_ids: list[UUID] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
