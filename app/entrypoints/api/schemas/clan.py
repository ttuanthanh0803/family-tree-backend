from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator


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


class ClanBase(BaseModel):
    name: str
    description: str | None = None
    avatar_url: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _normalize_required_text(value, "name")


class ClanCreate(ClanBase):
    pass


class ClanProvisionCreate(ClanBase):
    owner_user_id: UUID


class ClanUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    avatar_url: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        return _normalize_optional_text(value, "name")


class ClanResponse(ClanBase):
    id: UUID
    created_by: UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
