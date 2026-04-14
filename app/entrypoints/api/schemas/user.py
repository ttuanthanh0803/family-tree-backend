from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _normalize_required_text(value: str, field_name: str) -> str:
    normalized_value = value.strip()
    if not normalized_value:
        raise ValueError(f"{field_name} must not be blank")
    return normalized_value


def _normalize_optional_text(value: str | None, field_name: str) -> str | None:
    if value is None:
        return value

    normalized_value = value.strip()
    if not normalized_value:
        raise ValueError(f"{field_name} must not be blank")
    return normalized_value


class UserBase(BaseModel):
    phone_number: str
    full_name: str | None = None

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, value: str) -> str:
        return _normalize_required_text(value, "phone_number")


class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=72)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6, max_length=72)


class UserSelfUpdate(BaseModel):
    phone_number: str | None = None
    full_name: str | None = None
    avatar_url: str | None = None

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, value: str | None) -> str | None:
        return _normalize_optional_text(value, "phone_number")


class ManagedUserCreate(UserBase):
    avatar_url: str | None = None
    password: str | None = Field(default=None, min_length=6, max_length=72)
    is_active: bool = True
    must_change_password: bool = True


class UserResponse(UserBase):
    id: UUID
    avatar_url: str | None = None
    is_active: bool
    must_change_password: bool
    system_role: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ClanBrief(BaseModel):
    id: UUID
    name: str
    role: str
    linked_person_id: UUID | None = None
    linked_person_avatar_url: str | None = None

    model_config = ConfigDict(from_attributes=True)


class UserMeResponse(UserResponse):
    clans: list[ClanBrief] = Field(default_factory=list)
