from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased, selectinload

from app.adapters.repository.mappers import (
    create_fields,
    to_clan_membership_record,
    to_clan_record,
    to_user_record,
    update_fields,
)
from app.adapters.repository.models.clan import Clan
from app.adapters.repository.models.clan_member import ClanMember
from app.adapters.repository.models.user import User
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
from app.core.ports.identity import (
    ClanMembershipRepositoryPort,
    ClanRepositoryPort,
    UserRepositoryPort,
)


class SqlAlchemyUserRepository(UserRepositoryPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    @staticmethod
    def _apply_user_search(stmt, search: str | None):
        if not search:
            return stmt

        normalized_search = f"%{search.strip()}%"
        return stmt.where(
            or_(
                User.phone_number.ilike(normalized_search),
                User.full_name.ilike(normalized_search),
            )
        )

    async def get(self, user_id: UUID) -> UserRecord | None:
        result = await self._session.execute(select(User).where(User.id == user_id))
        user = result.scalars().first()
        return to_user_record(user) if user else None

    async def get_by_phone(self, phone_number: str) -> UserRecord | None:
        result = await self._session.execute(
            select(User).where(User.phone_number == phone_number)
        )
        user = result.scalars().first()
        return to_user_record(user) if user else None

    async def get_system_admin(self) -> UserRecord | None:
        result = await self._session.execute(
            select(User).where(User.is_system_admin == True)  # noqa: E712
        )
        user = result.scalars().first()
        return to_user_record(user) if user else None

    async def create(self, data: CreateUser) -> UserRecord:
        db_obj = User(**create_fields(data))
        self._session.add(db_obj)
        await self._session.flush()
        await self._session.refresh(db_obj)
        return to_user_record(db_obj)

    async def update(self, user_id: UUID, data: UpdateUser) -> UserRecord:
        result = await self._session.execute(select(User).where(User.id == user_id))
        user = result.scalars().first()
        if user is None:
            raise ValueError(f"User {user_id} not found")

        for field_name, value in update_fields(data).items():
            setattr(user, field_name, value)
        self._session.add(user)
        await self._session.flush()
        await self._session.refresh(user)
        return to_user_record(user)

    async def list(
        self, *, skip: int = 0, limit: int = 100, search: str | None = None
    ) -> list[AdminUserListItem]:
        stmt = (
            select(User, func.count(ClanMember.id).label("clan_count"))
            .outerjoin(
                ClanMember,
                and_(
                    ClanMember.user_id == User.id,
                    ClanMember.is_active == True,  # noqa: E712
                ),
            )
            .group_by(User.id)
            .order_by(User.is_system_admin.desc(), User.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        stmt = self._apply_user_search(stmt, search)
        result = await self._session.execute(stmt)
        return [
            AdminUserListItem(
                user=to_user_record(user),
                clan_count=int(clan_count or 0),
            )
            for user, clan_count in result.all()
        ]

    async def count(self) -> int:
        result = await self._session.execute(select(func.count(User.id)))
        return result.scalar_one()

    async def count_active(self) -> int:
        result = await self._session.execute(
            select(func.count(User.id)).where(User.is_active == True)  # noqa: E712
        )
        return result.scalar_one()

    async def count_filtered(self, *, search: str | None = None) -> int:
        stmt = select(func.count(User.id))
        stmt = self._apply_user_search(stmt, search)
        result = await self._session.execute(stmt)
        return result.scalar_one()


class SqlAlchemyClanRepository(ClanRepositoryPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    @staticmethod
    def _apply_clan_search(stmt, search: str | None):
        if not search:
            return stmt

        normalized_search = f"%{search.strip()}%"
        return stmt.where(Clan.name.ilike(normalized_search))

    @staticmethod
    def _to_admin_clan_list_item(
        clan: Clan,
        owner_user: User | None,
        member_count: int,
    ) -> AdminClanListItem:
        owner = None
        if owner_user is not None:
            owner = ClanOwnerRecord(
                id=owner_user.id,
                phone_number=owner_user.phone_number,
                full_name=owner_user.full_name,
                is_active=owner_user.is_active,
            )

        return AdminClanListItem(
            clan=to_clan_record(clan),
            owner=owner,
            member_count=int(member_count or 0),
        )

    async def get(self, clan_id: UUID) -> ClanRecord | None:
        result = await self._session.execute(select(Clan).where(Clan.id == clan_id))
        clan = result.scalars().first()
        return to_clan_record(clan) if clan else None

    async def list_for_user(self, user_id: UUID) -> list[ClanRecord]:
        stmt = (
            select(Clan)
            .join(ClanMember, ClanMember.clan_id == Clan.id)
            .where(
                ClanMember.user_id == user_id,
                ClanMember.is_active == True,  # noqa: E712
            )
        )
        result = await self._session.execute(stmt)
        return [to_clan_record(clan) for clan in result.scalars().all()]

    async def list(
        self, *, skip: int = 0, limit: int = 100, search: str | None = None
    ) -> list[AdminClanListItem]:
        owner_membership = aliased(ClanMember)
        owner_user = aliased(User)
        active_membership = aliased(ClanMember)
        stmt = (
            select(
                Clan,
                owner_user,
                func.count(active_membership.id).label("member_count"),
            )
            .outerjoin(
                owner_membership,
                and_(
                    owner_membership.clan_id == Clan.id,
                    owner_membership.role == "owner",
                    owner_membership.is_active == True,  # noqa: E712
                ),
            )
            .outerjoin(owner_user, owner_user.id == owner_membership.user_id)
            .outerjoin(
                active_membership,
                and_(
                    active_membership.clan_id == Clan.id,
                    active_membership.is_active == True,  # noqa: E712
                ),
            )
            .group_by(
                Clan.id,
                owner_user.id,
                owner_user.phone_number,
                owner_user.full_name,
                owner_user.is_active,
            )
            .order_by(Clan.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        stmt = self._apply_clan_search(stmt, search)
        result = await self._session.execute(stmt)
        return [
            self._to_admin_clan_list_item(clan, owner, member_count)
            for clan, owner, member_count in result.all()
        ]

    async def get_admin_view(self, clan_id: UUID) -> AdminClanListItem | None:
        owner_membership = aliased(ClanMember)
        owner_user = aliased(User)
        active_membership = aliased(ClanMember)
        stmt = (
            select(
                Clan,
                owner_user,
                func.count(active_membership.id).label("member_count"),
            )
            .outerjoin(
                owner_membership,
                and_(
                    owner_membership.clan_id == Clan.id,
                    owner_membership.role == "owner",
                    owner_membership.is_active == True,  # noqa: E712
                ),
            )
            .outerjoin(owner_user, owner_user.id == owner_membership.user_id)
            .outerjoin(
                active_membership,
                and_(
                    active_membership.clan_id == Clan.id,
                    active_membership.is_active == True,  # noqa: E712
                ),
            )
            .where(Clan.id == clan_id)
            .group_by(
                Clan.id,
                owner_user.id,
                owner_user.phone_number,
                owner_user.full_name,
                owner_user.is_active,
            )
        )
        result = await self._session.execute(stmt)
        row = result.first()
        if row is None:
            return None

        clan, owner, member_count = row
        return self._to_admin_clan_list_item(clan, owner, member_count)

    async def create(self, data: CreateClan) -> ClanRecord:
        clan = Clan(**create_fields(data))
        self._session.add(clan)
        await self._session.flush()
        await self._session.refresh(clan)
        return to_clan_record(clan)

    async def update(self, clan_id: UUID, data: UpdateClan) -> ClanRecord:
        result = await self._session.execute(select(Clan).where(Clan.id == clan_id))
        clan = result.scalars().first()
        if clan is None:
            raise ValueError(f"Clan {clan_id} not found")

        for field_name, value in update_fields(data).items():
            setattr(clan, field_name, value)
        self._session.add(clan)
        await self._session.flush()
        await self._session.refresh(clan)
        return to_clan_record(clan)

    async def delete(self, clan_id: UUID) -> bool:
        result = await self._session.execute(select(Clan).where(Clan.id == clan_id))
        clan = result.scalars().first()
        if clan is None:
            return False
        await self._session.delete(clan)
        await self._session.flush()
        return True

    async def count(self) -> int:
        result = await self._session.execute(select(func.count(Clan.id)))
        return result.scalar_one()

    async def count_filtered(self, *, search: str | None = None) -> int:
        stmt = select(func.count(Clan.id))
        stmt = self._apply_clan_search(stmt, search)
        result = await self._session.execute(stmt)
        return result.scalar_one()


class SqlAlchemyClanMembershipRepository(ClanMembershipRepositoryPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def get_by_clan_and_user(
        self, clan_id: UUID, user_id: UUID
    ) -> ClanMembershipRecord | None:
        result = await self._session.execute(
            select(ClanMember)
            .options(selectinload(ClanMember.clan))
            .where(
                and_(
                    ClanMember.clan_id == clan_id,
                    ClanMember.user_id == user_id,
                )
            )
        )
        membership = result.scalars().first()
        return to_clan_membership_record(membership) if membership else None

    async def list_for_user(self, user_id: UUID) -> list[ClanMembershipRecord]:
        result = await self._session.execute(
            select(ClanMember)
            .options(selectinload(ClanMember.clan))
            .where(
                ClanMember.user_id == user_id,
                ClanMember.is_active == True,  # noqa: E712
            )
        )
        return [to_clan_membership_record(item) for item in result.scalars().all()]

    async def list_for_clan(self, clan_id: UUID) -> list[ClanMembershipRecord]:
        result = await self._session.execute(
            select(ClanMember)
            .options(selectinload(ClanMember.clan))
            .where(ClanMember.clan_id == clan_id)
        )
        return [to_clan_membership_record(item) for item in result.scalars().all()]

    async def get_by_linked_member(
        self, clan_id: UUID, member_id: UUID
    ) -> ClanMembershipRecord | None:
        result = await self._session.execute(
            select(ClanMember)
            .options(selectinload(ClanMember.clan))
            .where(
                and_(
                    ClanMember.clan_id == clan_id,
                    ClanMember.linked_member_id == member_id,
                )
            )
        )
        membership = result.scalars().first()
        return to_clan_membership_record(membership) if membership else None

    async def create(self, data: CreateClanMembership) -> ClanMembershipRecord:
        membership = ClanMember(**create_fields(data))
        self._session.add(membership)
        await self._session.flush()
        await self._session.refresh(membership)
        return to_clan_membership_record(membership)

    async def update(
        self, clan_id: UUID, user_id: UUID, data: UpdateClanMembership
    ) -> ClanMembershipRecord:
        result = await self._session.execute(
            select(ClanMember)
            .options(selectinload(ClanMember.clan))
            .where(
                and_(
                    ClanMember.clan_id == clan_id,
                    ClanMember.user_id == user_id,
                )
            )
        )
        membership = result.scalars().first()
        if membership is None:
            raise ValueError(
                f"Clan membership for clan={clan_id} and user={user_id} not found"
            )

        for field_name, value in update_fields(data).items():
            setattr(membership, field_name, value)
        self._session.add(membership)
        await self._session.flush()
        await self._session.refresh(membership)
        return to_clan_membership_record(membership)

    async def delete(self, clan_id: UUID, user_id: UUID) -> bool:
        result = await self._session.execute(
            select(ClanMember).where(
                and_(
                    ClanMember.clan_id == clan_id,
                    ClanMember.user_id == user_id,
                )
            )
        )
        membership = result.scalars().first()
        if membership is None:
            return False
        await self._session.delete(membership)
        await self._session.flush()
        return True

    async def count_active(self) -> int:
        result = await self._session.execute(
            select(func.count(ClanMember.id)).where(
                ClanMember.is_active == True  # noqa: E712
            )
        )
        return result.scalar_one()
