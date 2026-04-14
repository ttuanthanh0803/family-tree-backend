from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class UserRecord:
    id: UUID
    phone_number: str
    hashed_password: str
    full_name: str | None
    avatar_url: str | None
    is_active: bool
    must_change_password: bool
    created_at: datetime
    updated_at: datetime
    system_role: str = "user"


@dataclass(slots=True)
class CreateUser:
    phone_number: str
    hashed_password: str
    full_name: str | None = None
    avatar_url: str | None = None
    is_active: bool = True
    must_change_password: bool = False
    system_role: str = "user"


@dataclass(slots=True)
class UpdateUser:
    phone_number: str | None = None
    full_name: str | None = None
    avatar_url: str | None = None
    is_active: bool | None = None
    hashed_password: str | None = None
    must_change_password: bool | None = None
    system_role: str | None = None
    fields_set: set[str] = field(default_factory=set)


@dataclass(slots=True)
class ClanRecord:
    id: UUID
    name: str
    description: str | None
    avatar_url: str | None
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True)
class CreateClan:
    name: str
    description: str | None = None
    avatar_url: str | None = None
    created_by: UUID | None = None


@dataclass(slots=True)
class UpdateClan:
    name: str | None = None
    description: str | None = None
    avatar_url: str | None = None
    fields_set: set[str] = field(default_factory=set)


@dataclass(slots=True)
class ClanMembershipRecord:
    id: UUID
    clan_id: UUID
    user_id: UUID
    role: str
    linked_person_id: UUID | None
    is_active: bool
    joined_at: datetime
    clan_name: str | None = None


@dataclass(slots=True)
class AdminUserListItem:
    user: UserRecord
    clan_count: int = 0


@dataclass(slots=True)
class ClanOwnerRecord:
    id: UUID
    phone_number: str
    full_name: str | None
    is_active: bool


@dataclass(slots=True)
class AdminClanListItem:
    clan: ClanRecord
    owner: ClanOwnerRecord | None = None
    member_count: int = 0


@dataclass(slots=True)
class CreateClanMembership:
    clan_id: UUID
    user_id: UUID
    role: str = "member"
    linked_person_id: UUID | None = None
    is_active: bool = True


@dataclass(slots=True)
class UpdateClanMembership:
    role: str | None = None
    linked_person_id: UUID | None = None
    is_active: bool | None = None
    fields_set: set[str] = field(default_factory=set)


@dataclass(slots=True)
class ClanBriefRecord:
    id: UUID
    name: str
    role: str
    linked_person_id: UUID | None = None
    linked_person_avatar_url: str | None = None


@dataclass(slots=True)
class AdminDashboardSummary:
    total_users: int
    active_users: int
    inactive_users: int
    total_clans: int
    active_clan_memberships: int
    system_admin: UserRecord | None = None


@dataclass(slots=True)
class UserProfile:
    user: UserRecord
    clans: list[ClanBriefRecord] = field(default_factory=list)


@dataclass(slots=True)
class AuthResult:
    access_token: str
    token_type: str
    must_change_password: bool
