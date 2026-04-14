from dataclasses import asdict, fields, is_dataclass
from typing import Any

from app.adapters.repository.models.clan import Clan
from app.adapters.repository.models.clan_member import ClanMember
from app.adapters.repository.models.notification import Notification
from app.adapters.repository.models.user import User
from app.core.models.identity import ClanMembershipRecord, ClanRecord, UserRecord
from app.core.models.notifications import NotificationRecord


def _dataclass_fields(data: Any) -> dict[str, Any]:
    if not is_dataclass(data):
        raise TypeError("Expected dataclass input")
    raw = asdict(data)
    raw.pop("fields_set", None)
    return raw


def _updated_fields(data: Any) -> dict[str, Any]:
    selected = getattr(data, "fields_set", None)
    if selected is None:
        return _dataclass_fields(data)
    return {
        field_name: getattr(data, field_name)
        for field_name in selected
        if field_name in {item.name for item in fields(data)}
    }


def to_user_record(user: User) -> UserRecord:
    return UserRecord(
        id=user.id,
        phone_number=user.phone_number,
        hashed_password=user.hashed_password,
        full_name=user.full_name,
        avatar_url=user.avatar_url,
        is_active=user.is_active,
        must_change_password=user.must_change_password,
        created_at=user.created_at,
        updated_at=user.updated_at,
        system_role=user.system_role,
    )


def to_clan_record(clan: Clan) -> ClanRecord:
    return ClanRecord(
        id=clan.id,
        name=clan.name,
        description=clan.description,
        avatar_url=clan.avatar_url,
        created_by=clan.created_by,
        created_at=clan.created_at,
        updated_at=clan.updated_at,
    )


def to_clan_membership_record(membership: ClanMember) -> ClanMembershipRecord:
    clan_name = membership.clan.name if getattr(membership, "clan", None) else None
    return ClanMembershipRecord(
        id=membership.id,
        clan_id=membership.clan_id,
        user_id=membership.user_id,
        role=membership.role,
        linked_person_id=membership.linked_person_id,
        is_active=membership.is_active,
        joined_at=membership.joined_at,
        clan_name=clan_name,
    )


def to_notification_record(notification: Notification) -> NotificationRecord:
    return NotificationRecord(
        id=notification.id,
        clan_id=notification.clan_id,
        sender_id=notification.sender_id,
        recipient_id=notification.recipient_id,
        title=notification.title,
        message=notification.message,
        notification_type=notification.notification_type,
        reference_type=notification.reference_type,
        reference_id=notification.reference_id,
        is_read=notification.is_read,
        read_at=notification.read_at,
        created_at=notification.created_at,
    )


def create_fields(data: Any) -> dict[str, Any]:
    return _dataclass_fields(data)


def update_fields(data: Any) -> dict[str, Any]:
    return _updated_fields(data)
