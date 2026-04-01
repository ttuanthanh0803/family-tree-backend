from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, and_, literal
from sqlalchemy.orm import aliased

from db.models.member import Member
from db.models.relationship import Relationship
from core.exceptions import AppException

class TreeService:
    @staticmethod
    async def get_family_tree_data(db: AsyncSession, root_id: UUID):
        """
        Fetches the root member, all descendants (biological or adopted), and their spouses.
        Based on giapha-os relationship logic.
        """
        # 1. Base query for the root member
        base = (
            select(Member)
            .where(Member.id == root_id)
            .cte(name="descendants", recursive=True)
        )

        # 2. Recursive part to find children
        rel_alias = aliased(Relationship)
        recursive = (
            select(Member)
            .join(rel_alias, Member.id == rel_alias.person_b_id)
            .join(base, rel_alias.person_a_id == base.c.id)
            .where(
                or_(rel_alias.type == "biological_child", rel_alias.type == "adopted_child")
            )
        )

        descendants_cte = base.union(recursive)

        # Execute CTE to get descendant members
        stmt = select(Member).join(descendants_cte, Member.id == descendants_cte.c.id)
        result = await db.execute(stmt)
        descendant_members = list(result.scalars().all())

        if not descendant_members:
            return None

        descendant_ids = [m.id for m in descendant_members]

        # 3. Get all relationships involving any of these descendants
        # This includes marriages and child connections
        rels_stmt = select(Relationship).where(
            or_(
                Relationship.person_a_id.in_(descendant_ids),
                Relationship.person_b_id.in_(descendant_ids),
            )
        )
        rels_result = await db.execute(rels_stmt)
        relationships = list(rels_result.scalars().all())

        # 4. Get all spouses (members in marriage relationships who are not descendants)
        spouse_ids = set()
        for r in relationships:
            if r.type == "marriage":
                if r.person_a_id not in descendant_ids:
                    spouse_ids.add(r.person_a_id)
                if r.person_b_id not in descendant_ids:
                    spouse_ids.add(r.person_b_id)

        spouse_members = []
        if spouse_ids:
            spouses_stmt = select(Member).where(Member.id.in_(spouse_ids))
            spouses_result = await db.execute(spouses_stmt)
            spouse_members = list(spouses_result.scalars().all())

        # Combine all members (descendants + spouses)
        # Using a dictionary to ensure no duplicates if someone is somehow both
        all_members_dict = {m.id: m for m in descendant_members + spouse_members}
        all_members = list(all_members_dict.values())

        return {"members": all_members, "relationships": relationships, "root_id": root_id}

    @staticmethod
    async def get_ancestors_data(db: AsyncSession, root_id: UUID, max_depth: int = 4):
        """
        Fetches the pedigree tree (Ancestors) moving upwards:
        From member -> parents -> grandparents up to max_depth.
        Includes spouses of these ancestors (dâu/rể).
        """
        # 1. Base query: the root member at depth 0
        base = (
            select(Member.id.label("id"), literal(0).label("depth"))
            .where(Member.id == root_id)
            .cte(name="ancestors", recursive=True)
        )

        # 2. Recursive part: finding the parents (person_a_id) where child is in base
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

        # Execute CTE to get ancestor IDs
        stmt = select(ancestors_cte.c.id)
        result = await db.execute(stmt)
        ancestor_ids = [row[0] for row in result.all()]

        if not ancestor_ids:
            return None

        # Get the actual member records for ancestors
        ancestors_stmt = select(Member).where(Member.id.in_(ancestor_ids))
        ancestors_result = await db.execute(ancestors_stmt)
        ancestor_members = list(ancestors_result.scalars().all())

        # 3. Get relationships:
        rels_stmt = select(Relationship).where(
            or_(
                Relationship.person_a_id.in_(ancestor_ids),
                Relationship.person_b_id.in_(ancestor_ids),
            )
        )
        rels_result = await db.execute(rels_stmt)
        relationships = list(rels_result.scalars().all())

        # 4. Fetch the spouses AND parents of spouses
        extra_member_ids = set()
        for r in relationships:
            if r.person_a_id not in ancestor_ids:
                extra_member_ids.add(r.person_a_id)
            if r.person_b_id not in ancestor_ids:
                extra_member_ids.add(r.person_b_id)

        extra_members = []
        if extra_member_ids:
            extra_stmt = select(Member).where(Member.id.in_(extra_member_ids))
            extra_result = await db.execute(extra_stmt)
            extra_members = list(extra_result.scalars().all())

        # 5. Combine and deduplicate
        all_members_dict = {m.id: m for m in ancestor_members + extra_members}
        all_members = list(all_members_dict.values())

        return {"members": all_members, "relationships": relationships, "root_id": root_id}

    @staticmethod
    async def get_network_data(db: AsyncSession, root_id: UUID, max_depth: int = 2):
        """
        Fetches the nuclear family network (Bidirectional Graph BFS) up to max_depth.
        Depth 1: Parents, Children, Spouses.
        Depth 2: Grandparents, Grandchildren, Siblings, Spouses' parents/children.
        """
        current_level_ids = {root_id}
        all_visited_ids = {root_id}
        all_relationships = []
        visited_rel_ids = set()

        for _ in range(max_depth):
            if not current_level_ids:
                break

            rels_stmt = select(Relationship).where(
                or_(
                    Relationship.person_a_id.in_(current_level_ids),
                    Relationship.person_b_id.in_(current_level_ids),
                )
            )
            rels_result = await db.execute(rels_stmt)
            level_rels = list(rels_result.scalars().all())

            next_level_ids = set()
            for r in level_rels:
                if r.id not in visited_rel_ids:
                    visited_rel_ids.add(r.id)
                    all_relationships.append(r)

                if r.person_a_id not in all_visited_ids:
                    next_level_ids.add(r.person_a_id)
                if r.person_b_id not in all_visited_ids:
                    next_level_ids.add(r.person_b_id)

            all_visited_ids.update(next_level_ids)
            current_level_ids = next_level_ids

        if not all_visited_ids:
            return None

        members_stmt = select(Member).where(Member.id.in_(all_visited_ids))
        members_result = await db.execute(members_stmt)
        all_members = list(members_result.scalars().all())

        return {
            "members": all_members,
            "relationships": all_relationships,
            "root_id": root_id,
        }
