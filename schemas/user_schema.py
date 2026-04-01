from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
from uuid import UUID

from typing import Literal


class UserBase(BaseModel):
    phone_number: str
    full_name: str | None = None
    role: Literal["admin", "editor", "member"] = "member"
    is_active: bool = True
    linked_member_id: UUID | None = None


class UserCreate(UserBase):
    password: str = Field(..., max_length=72)


class UserUpdate(BaseModel):
    phone_number: str | None = None
    full_name: str | None = None
    role: Literal["admin", "editor", "member"] | None = None
    is_active: bool | None = None
    linked_member_id: UUID | None = None
    password: str | None = Field(default=None, max_length=72)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6, max_length=72)


class UserInDBBase(UserBase):
    id: UUID
    must_change_password: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserResponse(UserInDBBase):
    pass
