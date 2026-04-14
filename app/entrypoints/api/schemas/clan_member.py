from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

AssignableClanRole = Literal["editor", "member"]
ClanRole = Literal["owner", "editor", "member"]


class ClanMemberBase(BaseModel):
    role: ClanRole = "member"
    linked_person_id: UUID | None = None


class ClanMemberCreate(BaseModel):
    user_id: UUID
    role: AssignableClanRole = "member"
    linked_person_id: UUID | None = None


class ClanMemberUpdate(BaseModel):
    role: AssignableClanRole | None = None
    linked_person_id: UUID | None = None
    is_active: bool | None = None


class ClanMemberResponse(BaseModel):
    id: UUID
    clan_id: UUID
    user_id: UUID
    role: str
    linked_person_id: UUID | None = None
    is_active: bool
    joined_at: datetime

    model_config = ConfigDict(from_attributes=True)
