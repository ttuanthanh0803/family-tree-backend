import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

PHONE_PATTERN = re.compile(r"^(0|\+84)\d{9,10}$")


def _validate_phone(value: str | None) -> str | None:
    if value is None:
        return value
    cleaned = value.strip()
    if not PHONE_PATTERN.match(cleaned):
        raise ValueError(
            "Số điện thoại không hợp lệ. VD: 0987654321 hoặc +84987654321"
        )
    return cleaned


class MemberBase(BaseModel):
    full_name: str
    gender: Literal["male", "female", "other"]

    birth_year: int | None = None
    birth_month: int | None = Field(default=None, ge=1, le=12)
    birth_day: int | None = Field(default=None, ge=1, le=31)

    death_year: int | None = None
    death_month: int | None = Field(default=None, ge=1, le=12)
    death_day: int | None = Field(default=None, ge=1, le=31)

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

    @field_validator("phone_number")
    @classmethod
    def validate_phone(cls, v: str | None) -> str | None:
        return _validate_phone(v)


class MemberCreate(MemberBase):
    pass


class MemberUpdate(BaseModel):
    full_name: str | None = None
    gender: Literal["male", "female", "other"] | None = None

    birth_year: int | None = None
    birth_month: int | None = Field(default=None, ge=1, le=12)
    birth_day: int | None = Field(default=None, ge=1, le=31)

    death_year: int | None = None
    death_month: int | None = Field(default=None, ge=1, le=12)
    death_day: int | None = Field(default=None, ge=1, le=31)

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

    @field_validator("phone_number")
    @classmethod
    def validate_phone(cls, v: str | None) -> str | None:
        return _validate_phone(v)


class MemberResponse(MemberBase):
    id: UUID
    clan_id: UUID
    death_month_lunar: int | None = None
    death_day_lunar: int | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
