from uuid import UUID

from sqlalchemy import and_, literal, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.models.member import Member
from app.models.relationship import Relationship
from app.schemas.tree import TreeResponse


async def get_family_tree_data(
    db: AsyncSession, root_id: UUID, clan_id: UUID
) -> TreeResponse | None:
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

    stmt = select(Member).join(descendants_cte, Member.id == descendants_cte.c.id)
    result = await db.execute(stmt)
    descendant_members = list(result.scalars().all())

    if not descendant_members:
        return None

    descendant_ids = [m.id for m in descendant_members]

    rels_stmt = select(Relationship).where(
        and_(
            Relationship.clan_id == clan_id,
            or_(
                Relationship.person_a_id.in_(descendant_ids),
                Relationship.person_b_id.in_(descendant_ids),
            ),
        )
    )
    rels_result = await db.execute(rels_stmt)
    relationships = list(rels_result.scalars().all())

    spouse_ids = set()
    for r in relationships:
        if r.type == "marriage":
            if r.person_a_id not in descendant_ids:
                spouse_ids.add(r.person_a_id)
            if r.person_b_id not in descendant_ids:
                spouse_ids.add(r.person_b_id)

    spouse_members: list[Member] = []
    if spouse_ids:
        spouses_result = await db.execute(
            select(Member).where(Member.id.in_(spouse_ids))
        )
        spouse_members = list(spouses_result.scalars().all())

    all_members_dict = {m.id: m for m in descendant_members + spouse_members}

    return TreeResponse(
        members=list(all_members_dict.values()),
        relationships=relationships,
        root_id=root_id,
    )


async def get_ancestors_data(
    db: AsyncSession, root_id: UUID, clan_id: UUID, max_depth: int = 4
) -> TreeResponse | None:
    base = (
        select(Member.id.label("id"), literal(0).label("depth"))
        .where(Member.id == root_id, Member.clan_id == clan_id)
        .cte(name="ancestors", recursive=True)
    )

    rel_alias = aliased(Relationship)
    recursive = (
        select(
            rel_alias.person_a_id.label("id"), (base.c.depth + 1).label("depth")
        )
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

    result = await db.execute(select(ancestors_cte.c.id))
    ancestor_ids = [row[0] for row in result.all()]

    if not ancestor_ids:
        return None

    ancestors_result = await db.execute(
        select(Member).where(Member.id.in_(ancestor_ids))
    )
    ancestor_members = list(ancestors_result.scalars().all())

    rels_result = await db.execute(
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
    for r in relationships:
        if r.person_a_id not in ancestor_ids:
            extra_member_ids.add(r.person_a_id)
        if r.person_b_id not in ancestor_ids:
            extra_member_ids.add(r.person_b_id)

    extra_members: list[Member] = []
    if extra_member_ids:
        extra_result = await db.execute(
            select(Member).where(Member.id.in_(extra_member_ids))
        )
        extra_members = list(extra_result.scalars().all())

    all_members_dict = {m.id: m for m in ancestor_members + extra_members}

    return TreeResponse(
        members=list(all_members_dict.values()),
        relationships=relationships,
        root_id=root_id,
    )


async def get_network_data(
    db: AsyncSession, root_id: UUID, clan_id: UUID, max_depth: int = 2
) -> TreeResponse | None:
    current_level_ids = {root_id}
    all_visited_ids = {root_id}
    all_relationships: list[Relationship] = []
    visited_rel_ids: set[UUID] = set()

    for _ in range(max_depth):
        if not current_level_ids:
            break

        rels_result = await db.execute(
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
        level_rels = list(rels_result.scalars().all())

        next_level_ids: set[UUID] = set()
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

    members_result = await db.execute(
        select(Member).where(Member.id.in_(all_visited_ids))
    )

    return TreeResponse(
        members=list(members_result.scalars().all()),
        relationships=all_relationships,
        root_id=root_id,
    )
