from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ClanBase(BaseModel):
    name: str
    description: str | None = None
    avatar_url: str | None = None


class ClanCreate(ClanBase):
    pass


class ClanUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    avatar_url: str | None = None


class ClanResponse(ClanBase):
    id: UUID
    created_by: UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
