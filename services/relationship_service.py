from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, and_

from crud import relationship_crud, member_crud
from db.models.relationship import Relationship
from schemas.relationship_schema import RelationshipCreate, RelationshipUpdate
from core.exceptions import (
    RelationshipNotFoundException,
    DuplicateRelationshipException,
    MemberNotFoundException,
)


class RelationshipService:
    @staticmethod
    async def _validate_members_exist(db: AsyncSession, person_a_id: UUID, person_b_id: UUID) -> None:
        """Validate both members exist before creating a relationship."""
        member_a = await member_crud.get_member(db, person_a_id)
        if not member_a:
            raise MemberNotFoundException(f"Thành viên A (id={person_a_id}) không tồn tại")

        member_b = await member_crud.get_member(db, person_b_id)
        if not member_b:
            raise MemberNotFoundException(f"Thành viên B (id={person_b_id}) không tồn tại")

    @staticmethod
    async def _check_duplicate(db: AsyncSession, relationship_in: RelationshipCreate) -> None:
        """Check for duplicate relationships in both directions."""
        result = await db.execute(
            select(Relationship).where(
                and_(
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

    @staticmethod
    async def get_relationship(db: AsyncSession, relationship_id: UUID) -> Relationship:
        relationship = await relationship_crud.get_relationship(db, relationship_id)
        if not relationship:
            raise RelationshipNotFoundException()
        return relationship

    @staticmethod
    async def get_relationships(db: AsyncSession, skip: int = 0, limit: int = 100) -> list[Relationship]:
        return await relationship_crud.get_relationships(db, skip=skip, limit=limit)

    @staticmethod
    async def create_relationship(db: AsyncSession, relationship_in: RelationshipCreate) -> Relationship:
        await RelationshipService._validate_members_exist(
            db, relationship_in.person_a_id, relationship_in.person_b_id
        )
        await RelationshipService._check_duplicate(db, relationship_in)
        return await relationship_crud.create_relationship(db, obj_in=relationship_in)

    @staticmethod
    async def update_relationship(db: AsyncSession, relationship_id: UUID, relationship_in: RelationshipUpdate) -> Relationship:
        relationship = await relationship_crud.get_relationship(db, relationship_id)
        if not relationship:
            raise RelationshipNotFoundException()
        return await relationship_crud.update_relationship(db, db_obj=relationship, obj_in=relationship_in)

    @staticmethod
    async def delete_relationship(db: AsyncSession, relationship_id: UUID) -> None:
        success = await relationship_crud.delete_relationship(db, relationship_id)
        if not success:
            raise RelationshipNotFoundException()
