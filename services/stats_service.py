from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from db.models.member import Member

class StatsService:
    @staticmethod
    async def get_family_stats(db: AsyncSession):
        # Total members
        result = await db.execute(select(func.count(Member.id)))
        total = result.scalar() or 0

        # Gender stats
        result = await db.execute(select(Member.gender, func.count(Member.id)).group_by(Member.gender))
        gender_counts = dict(result.all())
        male = gender_counts.get('male', 0)
        female = gender_counts.get('female', 0)
        other = gender_counts.get('other', 0)

        # Status stats
        result = await db.execute(select(Member.is_deceased, func.count(Member.id)).group_by(Member.is_deceased))
        status_counts = dict(result.all())
        living = status_counts.get(False, 0)
        deceased = status_counts.get(True, 0)

        # In-laws
        result = await db.execute(select(Member.gender, func.count(Member.id)).where(Member.is_in_law == True).group_by(Member.gender))
        in_law_counts = dict(result.all())
        daughters_in_law = in_law_counts.get('female', 0)
        sons_in_law = in_law_counts.get('male', 0)

        # First borns
        result = await db.execute(select(func.count(Member.id)).where(Member.birth_order == 1))
        first_born = result.scalar() or 0

        # Generation breakdown
        result = await db.execute(
            select(Member.generation, func.count(Member.id))
            .where(Member.generation.isnot(None))
            .group_by(Member.generation)
            .order_by(Member.generation)
        )
        gen_stats = [{"gen": int(gen), "count": count} for gen, count in result.all()]

        return {
            "total": total,
            "male": male,
            "female": female,
            "other": other,
            "deceased": deceased,
            "living": living,
            "daughtersInLaw": daughters_in_law,
            "sonsInLaw": sons_in_law,
            "firstBorn": first_born,
            "generationBreakdown": gen_stats
        }
