from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from db.models.member import Member
from db.models.relationship import Relationship
from schemas.member_schema import MemberResponse
from schemas.relationship_schema import RelationshipResponse


async def export_data(db: AsyncSession):
    members_result = await db.execute(select(Member))
    members = list(members_result.scalars().all())

    rels_result = await db.execute(select(Relationship))
    relationships = list(rels_result.scalars().all())

    return {
        "version": 2,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "persons": [
            MemberResponse.model_validate(m).model_dump(mode="json")
            for m in members
        ],
        "relationships": [
            RelationshipResponse.model_validate(r).model_dump(mode="json")
            for r in relationships
        ],
    }


async def import_data(db: AsyncSession, payload: dict):
    try:
        # Use nested savepoint so the outer session can rollback if anything fails
        async with db.begin_nested():
            await db.execute(delete(Relationship))
            await db.execute(delete(Member))

            if "persons" in payload:
                from uuid import UUID
                for p_data in payload["persons"]:
                    member = Member(
                        id=UUID(p_data["id"]) if isinstance(p_data["id"], str) else p_data["id"],
                        full_name=p_data["full_name"],
                        gender=p_data["gender"],
                        birth_year=p_data.get("birth_year"),
                        birth_month=p_data.get("birth_month"),
                        birth_day=p_data.get("birth_day"),
                        death_year=p_data.get("death_year"),
                        death_month=p_data.get("death_month"),
                        death_day=p_data.get("death_day"),
                        is_deceased=p_data.get("is_deceased", False),
                        is_in_law=p_data.get("is_in_law", False),
                        birth_order=p_data.get("birth_order"),
                        generation=p_data.get("generation"),
                        other_names=p_data.get("other_names"),
                        avatar_url=p_data.get("avatar_url"),
                        note=p_data.get("note"),
                        phone_number=p_data.get("phone_number"),
                        occupation=p_data.get("occupation"),
                        current_residence=p_data.get("current_residence"),
                    )
                    db.add(member)

            if "relationships" in payload:
                from uuid import UUID
                for r_data in payload["relationships"]:
                    rel = Relationship(
                        id=UUID(r_data["id"]) if r_data.get("id") and isinstance(r_data["id"], str) else r_data.get("id"),
                        type=r_data["type"],
                        person_a_id=UUID(r_data["person_a"]) if isinstance(r_data["person_a"], str) else r_data["person_a"],
                        person_b_id=UUID(r_data["person_b"]) if isinstance(r_data["person_b"], str) else r_data["person_b"],
                        note=r_data.get("note"),
                    )
                    db.add(rel)

        await db.commit()
    except Exception:
        await db.rollback()
        raise
