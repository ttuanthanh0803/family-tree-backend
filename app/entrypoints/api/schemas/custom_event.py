from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _validate_member_ids(member_ids: list[UUID]) -> list[UUID]:
    if len(member_ids) != len(set(member_ids)):
        raise ValueError("member_ids must not contain duplicates")
    return member_ids


class CustomEventBase(BaseModel):
    title: str
    description: str | None = None
    event_type: str = "custom"

    event_year: int | None = None
    event_month: int | None = Field(default=None, ge=1, le=12)
    event_day: int | None = Field(default=None, ge=1, le=31)

    is_recurring: bool = False
    member_ids: list[UUID] = Field(default_factory=list)

    @field_validator("member_ids")
    @classmethod
    def validate_member_ids(cls, value: list[UUID]) -> list[UUID]:
        return _validate_member_ids(value)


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
    member_ids: list[UUID] | None = None

    @field_validator("member_ids")
    @classmethod
    def validate_member_ids(cls, value: list[UUID] | None) -> list[UUID] | None:
        if value is None:
            return value
        return _validate_member_ids(value)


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
    member_ids: list[UUID] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
