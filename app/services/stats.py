from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.member import Member
from app.schemas.stats import StatsResponse


async def get_family_stats(db: AsyncSession, clan_id: UUID) -> StatsResponse:
    base = select(Member).where(Member.clan_id == clan_id).subquery()

    total = (await db.execute(select(func.count(base.c.id)))).scalar() or 0

    gender_rows = await db.execute(
        select(base.c.gender, func.count(base.c.id)).group_by(base.c.gender)
    )
    gender_counts = dict(gender_rows.all())

    status_rows = await db.execute(
        select(base.c.is_deceased, func.count(base.c.id)).group_by(base.c.is_deceased)
    )
    status_counts = dict(status_rows.all())

    in_law_rows = await db.execute(
        select(base.c.gender, func.count(base.c.id))
        .where(base.c.is_in_law == True)  # noqa: E712
        .group_by(base.c.gender)
    )
    in_law_counts = dict(in_law_rows.all())

    first_born = (
        await db.execute(
            select(func.count(base.c.id)).where(base.c.birth_order == 1)
        )
    ).scalar() or 0

    gen_rows = await db.execute(
        select(base.c.generation, func.count(base.c.id))
        .where(base.c.generation.isnot(None))
        .group_by(base.c.generation)
        .order_by(base.c.generation)
    )
    gen_stats = [{"gen": int(gen), "count": count} for gen, count in gen_rows.all()]

    return StatsResponse(
        total=total,
        male=gender_counts.get("male", 0),
        female=gender_counts.get("female", 0),
        other=gender_counts.get("other", 0),
        deceased=status_counts.get(True, 0),
        living=status_counts.get(False, 0),
        daughters_in_law=in_law_counts.get("female", 0),
        sons_in_law=in_law_counts.get("male", 0),
        first_born=first_born,
        generation_breakdown=gen_stats,
    )
