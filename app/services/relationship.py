from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import (
    DuplicateRelationshipException,
    MemberNotFoundException,
    RelationshipNotFoundException,
)
from app.models.relationship import Relationship
from app.repositories.member import member_repo
from app.repositories.relationship import relationship_repo
from app.schemas.relationship import RelationshipCreate, RelationshipUpdate


async def _validate_members_exist(
    db: AsyncSession, person_a_id: UUID, person_b_id: UUID, clan_id: UUID
) -> None:
    if not await member_repo.get_by_clan(db, person_a_id, clan_id):
        raise MemberNotFoundException(
            f"Thành viên A (id={person_a_id}) không tồn tại"
        )
    if not await member_repo.get_by_clan(db, person_b_id, clan_id):
        raise MemberNotFoundException(
            f"Thành viên B (id={person_b_id}) không tồn tại"
        )


async def _check_duplicate(
    db: AsyncSession, relationship_in: RelationshipCreate, clan_id: UUID
) -> None:
    result = await db.execute(
        select(Relationship).where(
            and_(
                Relationship.clan_id == clan_id,
                Relationship.type == relationship_in.type,
                or_(
                    and_(
                        Relationship.person_a_id == relationship_in.person_a_id,
                        Relationship.person_b_id == relationship_in.person_b_id,
                    ),
                    and_(
                        Relationship.person_a_id == relationship_in.person_b_id,
                        Relationship.person_b_id == relationship_in.person_a_id,
                    ),
                ),
            )
        )
    )
    if result.scalars().first():
        raise DuplicateRelationshipException()


async def get_relationship(
    db: AsyncSession, relationship_id: UUID, clan_id: UUID
) -> Relationship:
    rel = await relationship_repo.get_by_clan(db, relationship_id, clan_id)
    if not rel:
        raise RelationshipNotFoundException()
    return rel


async def get_relationships(
    db: AsyncSession, clan_id: UUID, skip: int = 0, limit: int = 100
) -> list[Relationship]:
    return await relationship_repo.get_multi_by_clan(
        db, clan_id, skip=skip, limit=limit
    )


async def create_relationship(
    db: AsyncSession, relationship_in: RelationshipCreate, clan_id: UUID
) -> Relationship:
    await _validate_members_exist(
        db, relationship_in.person_a_id, relationship_in.person_b_id, clan_id
    )
    await _check_duplicate(db, relationship_in, clan_id)
    result = await relationship_repo.create_for_clan(db, obj_in=relationship_in, clan_id=clan_id)
    await db.commit()
    return result


async def update_relationship(
    db: AsyncSession, relationship_id: UUID, relationship_in: RelationshipUpdate, clan_id: UUID
) -> Relationship:
    rel = await relationship_repo.get_by_clan(db, relationship_id, clan_id)
    if not rel:
        raise RelationshipNotFoundException()
    result = await relationship_repo.update(db, db_obj=rel, obj_in=relationship_in)
    await db.commit()
    return result


async def delete_relationship(
    db: AsyncSession, relationship_id: UUID, clan_id: UUID
) -> None:
    success = await relationship_repo.delete_by_clan(db, relationship_id, clan_id)
    if not success:
        raise RelationshipNotFoundException()
    await db.commit()
