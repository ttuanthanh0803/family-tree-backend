from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.params import DEFAULT_LIST_LIMIT, MAX_PAGE_LIMIT
from app.dependencies import get_db, require_clan_editor, require_clan_viewer
from app.models.clan_member import ClanMember
from app.schemas.relationship import (
    RelationshipCreate,
    RelationshipResponse,
    RelationshipUpdate,
)
from app.services import relationship as rel_service

router = APIRouter(tags=["Relationships"])


@router.get("", response_model=list[RelationshipResponse])
async def read_relationships(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_LIST_LIMIT, ge=1, le=MAX_PAGE_LIMIT),
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_viewer),
) -> list[RelationshipResponse]:
    return await rel_service.get_relationships(db, cm.clan_id, skip=skip, limit=limit)


@router.post("", response_model=RelationshipResponse, status_code=status.HTTP_201_CREATED)
async def create_relationship(
    rel_in: RelationshipCreate,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_editor),
) -> RelationshipResponse:
    return await rel_service.create_relationship(db, rel_in, cm.clan_id)


@router.patch("/{relationship_id}", response_model=RelationshipResponse)
async def update_relationship(
    relationship_id: UUID,
    rel_in: RelationshipUpdate,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_editor),
) -> RelationshipResponse:
    return await rel_service.update_relationship(db, relationship_id, rel_in, cm.clan_id)


@router.delete("/{relationship_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_relationship(
    relationship_id: UUID,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_editor),
) -> None:
    await rel_service.delete_relationship(db, relationship_id, cm.clan_id)
