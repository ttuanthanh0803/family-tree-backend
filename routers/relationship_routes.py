from uuid import UUID
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from schemas.relationship_schema import RelationshipCreate, RelationshipUpdate, RelationshipResponse
from services.relationship_service import RelationshipService

from core.deps import require_editor_or_admin, require_member
from db.models.user import User

router = APIRouter(prefix="/relationships", tags=["Relationships"])


@router.post("", response_model=RelationshipResponse, status_code=status.HTTP_201_CREATED)
async def create_relationship(
    relationship_in: RelationshipCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin)
) -> RelationshipResponse:
    return await RelationshipService.create_relationship(db, relationship_in)


@router.get("", response_model=list[RelationshipResponse])
async def read_relationships(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_member)
) -> list[RelationshipResponse]:
    return await RelationshipService.get_relationships(db, skip=skip, limit=limit)


@router.get("/{relationship_id}", response_model=RelationshipResponse)
async def read_relationship(
    relationship_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_member)
) -> RelationshipResponse:
    return await RelationshipService.get_relationship(db, relationship_id)


@router.patch("/{relationship_id}", response_model=RelationshipResponse)
async def update_relationship(
    relationship_id: UUID,
    relationship_in: RelationshipUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin)
) -> RelationshipResponse:
    return await RelationshipService.update_relationship(db, relationship_id, relationship_in)


@router.delete("/{relationship_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_relationship(
    relationship_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin)
) -> None:
    await RelationshipService.delete_relationship(db, relationship_id)
