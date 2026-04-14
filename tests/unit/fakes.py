from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timezone
from uuid import UUID, uuid4

from app.core.models.identity import (
    AdminClanListItem,
    AdminUserListItem,
    ClanMembershipRecord,
    ClanOwnerRecord,
    ClanRecord,
    CreateClan,
    CreateClanMembership,
    CreateUser,
    UpdateClan,
    UpdateClanMembership,
    UpdateUser,
    UserRecord,
)
from app.core.models.notifications import CreateNotification, NotificationRecord


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class FakeNotificationRepository:
    def __init__(self) -> None:
        self.records: dict[UUID, NotificationRecord] = {}

    async def list_for_user(
        self,
        user_id: UUID,
        *,
        unread_only: bool = False,
        skip: int = 0,
        limit: int = 50,
    ) -> list[NotificationRecord]:
        items = [
            item
            for item in self.records.values()
            if item.recipient_id == user_id and (not unread_only or not item.is_read)
        ]
        items.sort(key=lambda item: item.created_at, reverse=True)
        return items[skip : skip + limit]

    async def create(self, notification: CreateNotification) -> NotificationRecord:
        record = NotificationRecord(
            id=uuid4(),
            clan_id=notification.clan_id,
            sender_id=notification.sender_id,
            recipient_id=notification.recipient_id,
            title=notification.title,
            message=notification.message,
            notification_type=notification.notification_type,
            reference_type=notification.reference_type,
            reference_id=notification.reference_id,
            is_read=False,
            read_at=None,
            created_at=utc_now(),
        )
        self.records[record.id] = record
        return record

    async def mark_read(self, notification_id: UUID, user_id: UUID) -> bool:
        record = self.records.get(notification_id)
        if not record or record.recipient_id != user_id:
            return False
        self.records[notification_id] = replace(
            record,
            is_read=True,
            read_at=utc_now(),
        )
        return True

    async def mark_all_read(self, user_id: UUID) -> int:
        count = 0
        for notification_id, record in list(self.records.items()):
            if record.recipient_id == user_id and not record.is_read:
                self.records[notification_id] = replace(
                    record,
                    is_read=True,
                    read_at=utc_now(),
                )
                count += 1
        return count


class FakeUserRepository:
    def __init__(self, uow: FakeUnitOfWork) -> None:
        self._uow = uow
        self.records: dict[UUID, UserRecord] = {}

    @staticmethod
    def _matches_search(record: UserRecord, search: str | None) -> bool:
        if not search:
            return True

        normalized_search = search.strip().casefold()
        if not normalized_search:
            return True

        return normalized_search in record.phone_number.casefold() or (
            record.full_name is not None
            and normalized_search in record.full_name.casefold()
        )

    async def get(self, user_id: UUID) -> UserRecord | None:
        return self.records.get(user_id)

    async def get_by_phone(self, phone_number: str) -> UserRecord | None:
        return next(
            (
                item
                for item in self.records.values()
                if item.phone_number == phone_number
            ),
            None,
        )

    async def get_system_admin(self) -> UserRecord | None:
        return next(
            (item for item in self.records.values() if item.system_role == "admin"),
            None,
        )

    async def create(self, data: CreateUser) -> UserRecord:
        record = UserRecord(
            id=uuid4(),
            phone_number=data.phone_number,
            hashed_password=data.hashed_password,
            full_name=data.full_name,
            avatar_url=data.avatar_url,
            is_active=data.is_active,
            must_change_password=data.must_change_password,
            created_at=utc_now(),
            updated_at=utc_now(),
            system_role=data.system_role,
        )
        self.records[record.id] = record
        return record

    async def update(self, user_id: UUID, data: UpdateUser) -> UserRecord:
        current = self.records[user_id]
        updated = current
        for field_name in data.fields_set:
            updated = replace(updated, **{field_name: getattr(data, field_name)})
        updated = replace(updated, updated_at=utc_now())
        self.records[user_id] = updated
        return updated

    async def list(
        self, *, skip: int = 0, limit: int = 100, search: str | None = None
    ) -> list[AdminUserListItem]:
        items = [
            item for item in self.records.values() if self._matches_search(item, search)
        ]
        items.sort(
            key=lambda item: (item.system_role == "admin", item.created_at),
            reverse=True,
        )
        sliced_items = items[skip : skip + limit]
        return [
            AdminUserListItem(
                user=item,
                clan_count=sum(
                    1
                    for membership in self._uow.clan_members.records.values()
                    if membership.user_id == item.id
                    if membership.is_active
                ),
            )
            for item in sliced_items
        ]

    async def count(self) -> int:
        return len(self.records)

    async def count_active(self) -> int:
        return sum(1 for item in self.records.values() if item.is_active)

    async def count_filtered(self, *, search: str | None = None) -> int:
        return sum(
            1 for item in self.records.values() if self._matches_search(item, search)
        )


class FakeClanRepository:
    def __init__(self, uow: FakeUnitOfWork) -> None:
        self._uow = uow
        self.records: dict[UUID, ClanRecord] = {}

    @staticmethod
    def _matches_search(record: ClanRecord, search: str | None) -> bool:
        if not search:
            return True

        normalized_search = search.strip().casefold()
        if not normalized_search:
            return True

        return normalized_search in record.name.casefold()

    def _build_admin_view(self, record: ClanRecord) -> AdminClanListItem:
        owner_membership = next(
            (
                membership
                for membership in self._uow.clan_members.records.values()
                if membership.clan_id == record.id
                and membership.role == "owner"
                and membership.is_active
            ),
            None,
        )
        owner = None
        if owner_membership:
            owner_user = self._uow.users.records.get(owner_membership.user_id)
            if owner_user is not None:
                owner = ClanOwnerRecord(
                    id=owner_user.id,
                    phone_number=owner_user.phone_number,
                    full_name=owner_user.full_name,
                    is_active=owner_user.is_active,
                )

        member_count = sum(
            1
            for membership in self._uow.clan_members.records.values()
            if membership.clan_id == record.id and membership.is_active
        )
        return AdminClanListItem(
            clan=record,
            owner=owner,
            member_count=member_count,
        )

    async def get(self, clan_id: UUID) -> ClanRecord | None:
        return self.records.get(clan_id)

    async def list_for_user(self, user_id: UUID) -> list[ClanRecord]:
        clan_ids = [
            membership.clan_id
            for membership in self._uow.clan_members.records.values()
            if membership.user_id == user_id and membership.is_active
        ]
        return [self.records[clan_id] for clan_id in clan_ids]

    async def list(
        self, *, skip: int = 0, limit: int = 100, search: str | None = None
    ) -> list[AdminClanListItem]:
        items = [
            record for record in self.records.values() if self._matches_search(record, search)
        ]
        items.sort(key=lambda item: item.created_at, reverse=True)
        sliced_items = items[skip : skip + limit]
        return [self._build_admin_view(record) for record in sliced_items]

    async def get_admin_view(self, clan_id: UUID) -> AdminClanListItem | None:
        record = self.records.get(clan_id)
        if record is None:
            return None
        return self._build_admin_view(record)

    async def create(self, data: CreateClan) -> ClanRecord:
        record = ClanRecord(
            id=uuid4(),
            name=data.name,
            description=data.description,
            avatar_url=data.avatar_url,
            created_by=data.created_by,
            created_at=utc_now(),
            updated_at=utc_now(),
        )
        self.records[record.id] = record
        return record

    async def update(self, clan_id: UUID, data: UpdateClan) -> ClanRecord:
        current = self.records[clan_id]
        updated = current
        for field_name in data.fields_set:
            updated = replace(updated, **{field_name: getattr(data, field_name)})
        updated = replace(updated, updated_at=utc_now())
        self.records[clan_id] = updated
        return updated

    async def delete(self, clan_id: UUID) -> bool:
        return self.records.pop(clan_id, None) is not None

    async def count(self) -> int:
        return len(self.records)

    async def count_filtered(self, *, search: str | None = None) -> int:
        return sum(
            1 for record in self.records.values() if self._matches_search(record, search)
        )


class FakeClanMembershipRepository:
    def __init__(self, uow: FakeUnitOfWork) -> None:
        self._uow = uow
        self.records: dict[UUID, ClanMembershipRecord] = {}

    def _ensure_single_active_owner(
        self, *, clan_id: UUID, user_id: UUID, role: str, is_active: bool
    ) -> None:
        if role != "owner" or not is_active:
            return

        existing_owner = next(
            (
                item
                for item in self.records.values()
                if item.clan_id == clan_id
                and item.role == "owner"
                and item.is_active
                and item.user_id != user_id
            ),
            None,
        )
        if existing_owner is not None:
            raise ValueError("Each clan can only have one active owner")

    async def get_by_clan_and_user(
        self, clan_id: UUID, user_id: UUID
    ) -> ClanMembershipRecord | None:
        return next(
            (
                item
                for item in self.records.values()
                if item.clan_id == clan_id and item.user_id == user_id
            ),
            None,
        )

    async def list_for_user(self, user_id: UUID) -> list[ClanMembershipRecord]:
        return [
            replace(
                item,
                clan_name=(
                    self._uow.clans.records[item.clan_id].name
                    if item.clan_id in self._uow.clans.records
                    else item.clan_name
                ),
            )
            for item in self.records.values()
            if item.user_id == user_id and item.is_active
        ]

    async def list_for_clan(self, clan_id: UUID) -> list[ClanMembershipRecord]:
        return [
            replace(
                item,
                clan_name=(
                    self._uow.clans.records[item.clan_id].name
                    if item.clan_id in self._uow.clans.records
                    else item.clan_name
                ),
            )
            for item in self.records.values()
            if item.clan_id == clan_id
        ]

    async def get_by_linked_person(
        self, clan_id: UUID, person_id: UUID
    ) -> ClanMembershipRecord | None:
        return next(
            (
                item
                for item in self.records.values()
                if item.clan_id == clan_id and item.linked_person_id == person_id
            ),
            None,
        )

    async def create(self, data: CreateClanMembership) -> ClanMembershipRecord:
        self._ensure_single_active_owner(
            clan_id=data.clan_id,
            user_id=data.user_id,
            role=data.role,
            is_active=data.is_active,
        )
        record = ClanMembershipRecord(
            id=uuid4(),
            clan_id=data.clan_id,
            user_id=data.user_id,
            role=data.role,
            linked_person_id=data.linked_person_id,
            is_active=data.is_active,
            joined_at=utc_now(),
            clan_name=(
                self._uow.clans.records[data.clan_id].name
                if data.clan_id in self._uow.clans.records
                else None
            ),
        )
        self.records[record.id] = record
        return record

    async def update(
        self, clan_id: UUID, user_id: UUID, data: UpdateClanMembership
    ) -> ClanMembershipRecord:
        current = await self.get_by_clan_and_user(clan_id, user_id)
        if current is None:
            raise KeyError((clan_id, user_id))
        updated = current
        for field_name in data.fields_set:
            updated = replace(updated, **{field_name: getattr(data, field_name)})
        self._ensure_single_active_owner(
            clan_id=updated.clan_id,
            user_id=updated.user_id,
            role=updated.role,
            is_active=updated.is_active,
        )
        self.records[updated.id] = updated
        return updated

    async def delete(self, clan_id: UUID, user_id: UUID) -> bool:
        current = await self.get_by_clan_and_user(clan_id, user_id)
        if current is None:
            return False
        del self.records[current.id]
        return True

    async def count_active(self) -> int:
        return sum(1 for item in self.records.values() if item.is_active)


class FakePersonRepository:
    async def get(self, person_id, viewer_clan_id):
        return None


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.notifications = FakeNotificationRepository()
        self.users = FakeUserRepository(self)
        self.clans = FakeClanRepository(self)
        self.clan_members = FakeClanMembershipRepository(self)
        self.persons = FakePersonRepository()
        self.commit_count = 0
        self.rollback_count = 0

    async def commit(self) -> None:
        self.commit_count += 1

    async def rollback(self) -> None:
        self.rollback_count += 1


class FakePasswordHasher:
    def hash_password(self, password: str) -> str:
        return f"hashed::{password}"

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return hashed_password == f"hashed::{plain_password}"


class FakeTokenService:
    def __init__(self) -> None:
        self.tokens: dict[str, str] = {}

    def create_access_token(self, subject: str) -> str:
        token = f"token::{subject}"
        self.tokens[token] = subject
        return token

    def decode_subject(self, token: str) -> str | None:
        return self.tokens.get(token)


class FrozenClock:
    def __init__(self, value: date) -> None:
        self._value = value

    def today(self) -> date:
        return self._value
