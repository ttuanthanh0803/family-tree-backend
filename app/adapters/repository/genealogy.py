from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import and_, func, literal, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.adapters.repository.mappers import (
    create_fields,
    to_event_member_record,
    to_member_record,
    to_relationship_record,
    update_fields,
)
from app.adapters.repository.models.member import Member
from app.adapters.repository.models.relationship import Relationship
from app.core.models.genealogy import (
    CreateMember,
    CreateRelationship,
    FamilyEventsSummary,
    GenerationStatRecord,
    MemberRecord,
    RelationshipRecord,
    StatsSummary,
    TreeSnapshot,
    UpdateMember,
    UpdateRelationship,
)
from app.core.ports.genealogy import (
    GenealogyReadPort,
    MemberRepositoryPort,
    RelationshipRepositoryPort,
)

UPCOMING_DAYS_WINDOW = 30


class SqlAlchemyMemberRepository(MemberRepositoryPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def get(self, member_id: UUID, clan_id: UUID) -> MemberRecord | None:
        result = await self._session.execute(
            select(Member).where(Member.id == member_id, Member.clan_id == clan_id)
        )
        member = result.scalars().first()
        return to_member_record(member) if member else None

    async def list(
        self, clan_id: UUID, *, skip: int = 0, limit: int = 100
    ) -> list[MemberRecord]:
        result = await self._session.execute(
            select(Member)
            .where(Member.clan_id == clan_id)
            .order_by(Member.created_at)
            .offset(skip)
            .limit(limit)
        )
        return [to_member_record(member) for member in result.scalars().all()]

    async def get_by_phone(
        self, phone_number: str, clan_id: UUID
    ) -> MemberRecord | None:
        result = await self._session.execute(
            select(Member).where(
                Member.phone_number == phone_number,
                Member.clan_id == clan_id,
            )
        )
        member = result.scalars().first()
        return to_member_record(member) if member else None

    async def create(self, clan_id: UUID, data: CreateMember) -> MemberRecord:
        payload = create_fields(data)
        payload["clan_id"] = clan_id
        member = Member(**payload)
        self._session.add(member)
        await self._session.flush()
        await self._session.refresh(member)
        return to_member_record(member)

    async def update(
        self, member_id: UUID, clan_id: UUID, data: UpdateMember
    ) -> MemberRecord:
        result = await self._session.execute(
            select(Member).where(Member.id == member_id, Member.clan_id == clan_id)
        )
        member = result.scalars().first()
        if member is None:
            raise ValueError(f"Member {member_id} not found")

        for field_name, value in update_fields(data).items():
            setattr(member, field_name, value)
        self._session.add(member)
        await self._session.flush()
        await self._session.refresh(member)
        return to_member_record(member)

    async def delete(self, member_id: UUID, clan_id: UUID) -> bool:
        result = await self._session.execute(
            select(Member).where(Member.id == member_id, Member.clan_id == clan_id)
        )
        member = result.scalars().first()
        if member is None:
            return False
        await self._session.delete(member)
        await self._session.flush()
        return True


class SqlAlchemyRelationshipRepository(RelationshipRepositoryPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def get(
        self, relationship_id: UUID, clan_id: UUID
    ) -> RelationshipRecord | None:
        result = await self._session.execute(
            select(Relationship).where(
                Relationship.id == relationship_id,
                Relationship.clan_id == clan_id,
            )
        )
        relationship = result.scalars().first()
        return to_relationship_record(relationship) if relationship else None

    async def list(
        self, clan_id: UUID, *, skip: int = 0, limit: int = 100
    ) -> list[RelationshipRecord]:
        result = await self._session.execute(
            select(Relationship)
            .where(Relationship.clan_id == clan_id)
            .offset(skip)
            .limit(limit)
        )
        return [
            to_relationship_record(relationship)
            for relationship in result.scalars().all()
        ]

    async def find_duplicate(
        self, clan_id: UUID, data: CreateRelationship
    ) -> RelationshipRecord | None:
        result = await self._session.execute(
            select(Relationship).where(
                and_(
                    Relationship.clan_id == clan_id,
                    Relationship.type == data.type,
                    or_(
                        and_(
                            Relationship.person_a_id == data.person_a_id,
                            Relationship.person_b_id == data.person_b_id,
                        ),
                        and_(
                            Relationship.person_a_id == data.person_b_id,
                            Relationship.person_b_id == data.person_a_id,
                        ),
                    ),
                )
            )
        )
        relationship = result.scalars().first()
        return to_relationship_record(relationship) if relationship else None

    async def create(
        self, clan_id: UUID, data: CreateRelationship
    ) -> RelationshipRecord:
        payload = create_fields(data)
        payload["clan_id"] = clan_id
        relationship = Relationship(**payload)
        self._session.add(relationship)
        await self._session.flush()
        await self._session.refresh(relationship)
        return to_relationship_record(relationship)

    async def update(
        self, relationship_id: UUID, clan_id: UUID, data: UpdateRelationship
    ) -> RelationshipRecord:
        result = await self._session.execute(
            select(Relationship).where(
                Relationship.id == relationship_id,
                Relationship.clan_id == clan_id,
            )
        )
        relationship = result.scalars().first()
        if relationship is None:
            raise ValueError(f"Relationship {relationship_id} not found")

        for field_name, value in update_fields(data).items():
            setattr(relationship, field_name, value)
        self._session.add(relationship)
        await self._session.flush()
        await self._session.refresh(relationship)
        return to_relationship_record(relationship)

    async def delete(self, relationship_id: UUID, clan_id: UUID) -> bool:
        result = await self._session.execute(
            select(Relationship).where(
                Relationship.id == relationship_id,
                Relationship.clan_id == clan_id,
            )
        )
        relationship = result.scalars().first()
        if relationship is None:
            return False
        await self._session.delete(relationship)
        await self._session.flush()
        return True


class SqlAlchemyGenealogyReadRepository(GenealogyReadPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def get_tree(self, root_id: UUID, clan_id: UUID) -> TreeSnapshot | None:
        base = (
            select(Member)
            .where(Member.id == root_id, Member.clan_id == clan_id)
            .cte(name="descendants", recursive=True)
        )

        rel_alias = aliased(Relationship)
        recursive = (
            select(Member)
            .join(rel_alias, Member.id == rel_alias.person_b_id)
            .join(base, rel_alias.person_a_id == base.c.id)
            .where(
                or_(
                    rel_alias.type == "biological_child",
                    rel_alias.type == "adopted_child",
                )
            )
        )

        descendants_cte = base.union(recursive)
        result = await self._session.execute(
            select(Member).join(descendants_cte, Member.id == descendants_cte.c.id)
        )
        descendant_members = list(result.scalars().all())
        if not descendant_members:
            return None

        descendant_ids = [member.id for member in descendant_members]
        rels_result = await self._session.execute(
            select(Relationship).where(
                and_(
                    Relationship.clan_id == clan_id,
                    or_(
                        Relationship.person_a_id.in_(descendant_ids),
                        Relationship.person_b_id.in_(descendant_ids),
                    ),
                )
            )
        )
        relationships = list(rels_result.scalars().all())

        spouse_ids = set()
        for relationship in relationships:
            if relationship.type != "marriage":
                continue
            if relationship.person_a_id not in descendant_ids:
                spouse_ids.add(relationship.person_a_id)
            if relationship.person_b_id not in descendant_ids:
                spouse_ids.add(relationship.person_b_id)

        spouse_members: list[Member] = []
        if spouse_ids:
            spouses_result = await self._session.execute(
                select(Member).where(Member.id.in_(spouse_ids))
            )
            spouse_members = list(spouses_result.scalars().all())

        members = [to_member_record(item) for item in descendant_members + spouse_members]
        unique_members = {member.id: member for member in members}
        return TreeSnapshot(
            root_id=root_id,
            members=list(unique_members.values()),
            relationships=[to_relationship_record(item) for item in relationships],
        )

    async def get_ancestors(
        self, root_id: UUID, clan_id: UUID, max_depth: int
    ) -> TreeSnapshot | None:
        base = (
            select(Member.id.label("id"), literal(0).label("depth"))
            .where(Member.id == root_id, Member.clan_id == clan_id)
            .cte(name="ancestors", recursive=True)
        )

        rel_alias = aliased(Relationship)
        recursive = (
            select(rel_alias.person_a_id.label("id"), (base.c.depth + 1).label("depth"))
            .join(base, rel_alias.person_b_id == base.c.id)
            .where(
                and_(
                    or_(
                        rel_alias.type == "biological_child",
                        rel_alias.type == "adopted_child",
                    ),
                    base.c.depth < max_depth,
                )
            )
        )

        ancestors_cte = base.union(recursive)
        result = await self._session.execute(select(ancestors_cte.c.id))
        ancestor_ids = [row[0] for row in result.all()]
        if not ancestor_ids:
            return None

        ancestors_result = await self._session.execute(
            select(Member).where(Member.id.in_(ancestor_ids))
        )
        ancestor_members = list(ancestors_result.scalars().all())

        rels_result = await self._session.execute(
            select(Relationship).where(
                and_(
                    Relationship.clan_id == clan_id,
                    or_(
                        Relationship.person_a_id.in_(ancestor_ids),
                        Relationship.person_b_id.in_(ancestor_ids),
                    ),
                )
            )
        )
        relationships = list(rels_result.scalars().all())

        extra_member_ids = set()
        for relationship in relationships:
            if relationship.person_a_id not in ancestor_ids:
                extra_member_ids.add(relationship.person_a_id)
            if relationship.person_b_id not in ancestor_ids:
                extra_member_ids.add(relationship.person_b_id)

        extra_members: list[Member] = []
        if extra_member_ids:
            extra_result = await self._session.execute(
                select(Member).where(Member.id.in_(extra_member_ids))
            )
            extra_members = list(extra_result.scalars().all())

        members = [to_member_record(item) for item in ancestor_members + extra_members]
        unique_members = {member.id: member for member in members}
        return TreeSnapshot(
            root_id=root_id,
            members=list(unique_members.values()),
            relationships=[to_relationship_record(item) for item in relationships],
        )

    async def get_network(
        self, root_id: UUID, clan_id: UUID, max_depth: int
    ) -> TreeSnapshot | None:
        current_level_ids = {root_id}
        all_visited_ids = {root_id}
        all_relationships: list[Relationship] = []
        visited_relationship_ids: set[UUID] = set()

        for _ in range(max_depth):
            if not current_level_ids:
                break

            rels_result = await self._session.execute(
                select(Relationship).where(
                    and_(
                        Relationship.clan_id == clan_id,
                        or_(
                            Relationship.person_a_id.in_(current_level_ids),
                            Relationship.person_b_id.in_(current_level_ids),
                        ),
                    )
                )
            )
            level_relationships = list(rels_result.scalars().all())

            next_level_ids: set[UUID] = set()
            for relationship in level_relationships:
                if relationship.id not in visited_relationship_ids:
                    visited_relationship_ids.add(relationship.id)
                    all_relationships.append(relationship)

                if relationship.person_a_id not in all_visited_ids:
                    next_level_ids.add(relationship.person_a_id)
                if relationship.person_b_id not in all_visited_ids:
                    next_level_ids.add(relationship.person_b_id)

            all_visited_ids.update(next_level_ids)
            current_level_ids = next_level_ids

        if not all_visited_ids:
            return None

        members_result = await self._session.execute(
            select(Member).where(Member.id.in_(all_visited_ids))
        )
        return TreeSnapshot(
            root_id=root_id,
            members=[to_member_record(item) for item in members_result.scalars().all()],
            relationships=[
                to_relationship_record(item) for item in all_relationships
            ],
        )

    async def get_stats(self, clan_id: UUID) -> StatsSummary:
        base = select(Member).where(Member.clan_id == clan_id).subquery()
        total = (await self._session.execute(select(func.count(base.c.id)))).scalar() or 0

        gender_rows = await self._session.execute(
            select(base.c.gender, func.count(base.c.id)).group_by(base.c.gender)
        )
        gender_counts = dict(gender_rows.all())

        status_rows = await self._session.execute(
            select(base.c.is_deceased, func.count(base.c.id)).group_by(base.c.is_deceased)
        )
        status_counts = dict(status_rows.all())

        in_law_rows = await self._session.execute(
            select(base.c.gender, func.count(base.c.id))
            .where(base.c.is_in_law == True)  # noqa: E712
            .group_by(base.c.gender)
        )
        in_law_counts = dict(in_law_rows.all())

        first_born = (
            await self._session.execute(
                select(func.count(base.c.id)).where(base.c.birth_order == 1)
            )
        ).scalar() or 0

        generation_rows = await self._session.execute(
            select(base.c.generation, func.count(base.c.id))
            .where(base.c.generation.isnot(None))
            .group_by(base.c.generation)
            .order_by(base.c.generation)
        )
        generation_breakdown = [
            GenerationStatRecord(gen=int(gen), count=count)
            for gen, count in generation_rows.all()
        ]

        return StatsSummary(
            total=total,
            male=gender_counts.get("male", 0),
            female=gender_counts.get("female", 0),
            other=gender_counts.get("other", 0),
            deceased=status_counts.get(True, 0),
            living=status_counts.get(False, 0),
            daughters_in_law=in_law_counts.get("female", 0),
            sons_in_law=in_law_counts.get("male", 0),
            first_born=first_born,
            generation_breakdown=generation_breakdown,
        )

    async def get_events(self, clan_id: UUID, today: date) -> FamilyEventsSummary:
        birthdays = await self._get_upcoming(
            clan_id=clan_id,
            month_attr="birth_month",
            day_attr="birth_day",
            today=today,
            deceased_only=False,
        )
        deaths = await self._get_upcoming_lunar_deaths(clan_id=clan_id, today=today)
        return FamilyEventsSummary(
            upcoming_birthdays=[to_event_member_record(item) for item in birthdays],
            upcoming_death_anniversaries=[
                to_event_member_record(item) for item in deaths
            ],
        )

    async def _get_upcoming(
        self,
        *,
        clan_id: UUID,
        month_attr: str,
        day_attr: str,
        today: date,
        deceased_only: bool,
    ) -> list[Member]:
        query = select(Member).where(
            Member.clan_id == clan_id,
            getattr(Member, month_attr).isnot(None),
            getattr(Member, day_attr).isnot(None),
        )
        if deceased_only:
            query = query.where(Member.is_deceased == True)  # noqa: E712

        result = await self._session.execute(query)
        candidates = result.scalars().all()
        window_end = today + timedelta(days=UPCOMING_DAYS_WINDOW)
        return [
            member
            for member in candidates
            if self._solar_event_in_window(
                getattr(member, month_attr),
                getattr(member, day_attr),
                today,
                window_end,
            )
        ]

    async def _get_upcoming_lunar_deaths(
        self, *, clan_id: UUID, today: date
    ) -> list[Member]:
        result = await self._session.execute(
            select(Member).where(
                Member.clan_id == clan_id,
                Member.is_deceased == True,  # noqa: E712
            )
        )
        candidates = result.scalars().all()
        window_end = today + timedelta(days=UPCOMING_DAYS_WINDOW)
        upcoming: list[Member] = []

        try:
            from lunardate import LunarDate

            has_lunar_date = True
        except ImportError:
            has_lunar_date = False

        for member in candidates:
            if (
                has_lunar_date
                and member.death_month_lunar
                and member.death_day_lunar
                and self._lunar_event_in_window(
                    LunarDate,
                    member.death_month_lunar,
                    member.death_day_lunar,
                    today,
                    window_end,
                )
            ):
                upcoming.append(member)
                continue

            if (
                member.death_month
                and member.death_day
                and self._solar_event_in_window(
                    member.death_month,
                    member.death_day,
                    today,
                    window_end,
                )
            ):
                upcoming.append(member)

        return upcoming

    @staticmethod
    def _solar_event_in_window(
        month: int, day: int, today: date, window_end: date
    ) -> bool:
        try:
            event = date(today.year, month, day)
        except ValueError:
            return False
        if today <= event <= window_end:
            return True
        try:
            next_event = date(today.year + 1, month, day)
        except ValueError:
            return False
        return today <= next_event <= window_end

    @staticmethod
    def _lunar_event_in_window(
        lunar_date_cls: type,
        lunar_month: int,
        lunar_day: int,
        today: date,
        window_end: date,
    ) -> bool:
        for year in (today.year, today.year + 1):
            try:
                lunar_date = lunar_date_cls(year, lunar_month, lunar_day)
                solar = lunar_date.toSolarDate()
                solar_date = date(solar.year, solar.month, solar.day)
            except (ValueError, Exception):
                continue
            if today <= solar_date <= window_end:
                return True
        return False
