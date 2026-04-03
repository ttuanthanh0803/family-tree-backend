from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class UserBase(BaseModel):
    phone_number: str
    full_name: str | None = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=72)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6, max_length=72)


class UserSelfUpdate(BaseModel):
    phone_number: str | None = None
    full_name: str | None = None
    avatar_url: str | None = None


class UserResponse(UserBase):
    id: UUID
    avatar_url: str | None = None
    is_active: bool
    must_change_password: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ClanBrief(BaseModel):
    """Minimal clan info returned alongside user profile."""
    id: UUID
    name: str
    role: str

    model_config = ConfigDict(from_attributes=True)


class UserMeResponse(UserResponse):
    """Extended response for GET /users/me including clan memberships."""
    clans: list[ClanBrief] = Field(default_factory=list)
