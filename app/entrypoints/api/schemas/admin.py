from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator

from app.entrypoints.api.schemas.clan import ClanResponse, ClanUpdate
from app.entrypoints.api.schemas.user import UserResponse


class AdminDashboardResponse(BaseModel):
    total_users: int
    active_users: int
    inactive_users: int
    total_clans: int
    active_clan_memberships: int
    system_admin: UserResponse | None = None


class AdminUserUpdate(BaseModel):
    phone_number: str | None = None
    full_name: str | None = None
    avatar_url: str | None = None
    must_change_password: bool | None = None

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, value: str | None) -> str | None:
        if value is None:
            return value

        normalized_value = value.strip()
        if not normalized_value:
            raise ValueError("phone_number must not be blank")
        return normalized_value


class AdminUserListItemResponse(UserResponse):
    clan_count: int = 0


class AdminUserListResponse(BaseModel):
    items: list[AdminUserListItemResponse]
    total: int
    skip: int
    limit: int


class ClanOwnerResponse(BaseModel):
    id: UUID
    phone_number: str
    full_name: str | None = None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class AdminClanResponse(ClanResponse):
    owner: ClanOwnerResponse | None = None
    member_count: int = 0


class AdminClanListResponse(BaseModel):
    items: list[AdminClanResponse]
    total: int
    skip: int
    limit: int


class AdminClanUpdate(ClanUpdate):
    pass


class TransferClanOwnerRequest(BaseModel):
    owner_user_id: UUID
