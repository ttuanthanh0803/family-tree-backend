from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.lunar import compute_lunar_death_date
from app.models.member import Member
from app.models.relationship import Relationship
from app.schemas.data import ImportPayload
from app.schemas.member import MemberResponse
from app.schemas.relationship import RelationshipResponse


async def export_data(db: AsyncSession, clan_id: UUID) -> dict:
    members_result = await db.execute(
        select(Member).where(Member.clan_id == clan_id)
    )
    members = list(members_result.scalars().all())

    rels_result = await db.execute(
        select(Relationship).where(Relationship.clan_id == clan_id)
    )
    relationships = list(rels_result.scalars().all())

    return {
        "version": 2,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "persons": [
            MemberResponse.model_validate(m).model_dump(mode="json") for m in members
        ],
        "relationships": [
            RelationshipResponse.model_validate(r).model_dump(mode="json")
            for r in relationships
        ],
    }

async def import_data(db: AsyncSession, payload: ImportPayload, clan_id: UUID) -> None:
    try:
        async with db.begin_nested():
            await db.execute(
                delete(Relationship).where(Relationship.clan_id == clan_id)
            )
            await db.execute(
                delete(Member).where(Member.clan_id == clan_id)
            )

            for member_data in payload.persons:
                death_month_lunar = member_data.death_month_lunar
                death_day_lunar = member_data.death_day_lunar

                if not (death_month_lunar and death_day_lunar):
                    death_month_lunar, death_day_lunar = compute_lunar_death_date(
                        member_data.death_year,
                        member_data.death_month,
                        member_data.death_day,
                    )

                member = Member(
                    id=member_data.id,
                    clan_id=clan_id,
                    full_name=member_data.full_name,
                    gender=member_data.gender,
                    birth_year=member_data.birth_year,
                    birth_month=member_data.birth_month,
                    birth_day=member_data.birth_day,
                    death_year=member_data.death_year,
                    death_month=member_data.death_month,
                    death_day=member_data.death_day,
                    death_month_lunar=death_month_lunar,
                    death_day_lunar=death_day_lunar,
                    is_deceased=member_data.is_deceased,
                    is_in_law=member_data.is_in_law,
                    birth_order=member_data.birth_order,
                    generation=member_data.generation,
                    other_names=member_data.other_names,
                    avatar_url=member_data.avatar_url,
                    note=member_data.note,
                    phone_number=member_data.phone_number,
                    occupation=member_data.occupation,
                    current_residence=member_data.current_residence,
                )
                db.add(member)

            for relationship_data in payload.relationships:
                rel = Relationship(
                    id=relationship_data.id,
                    clan_id=clan_id,
                    type=relationship_data.type,
                    person_a_id=relationship_data.person_a_id,
                    person_b_id=relationship_data.person_b_id,
                    note=relationship_data.note,
                    event_year=relationship_data.event_year,
                    event_month=relationship_data.event_month,
                    event_day=relationship_data.event_day,
                    end_year=relationship_data.end_year,
                    end_month=relationship_data.end_month,
                    end_day=relationship_data.end_day,
                    is_active=relationship_data.is_active,
                )
                db.add(rel)

        await db.commit()
    except Exception:
        await db.rollback()
        raise
