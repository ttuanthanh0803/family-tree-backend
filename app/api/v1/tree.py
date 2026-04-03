from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.params import (
    DEFAULT_ANCESTOR_DEPTH,
    DEFAULT_NETWORK_DEPTH,
    MAX_TREE_DEPTH,
)
from app.dependencies import get_db, require_clan_viewer
from app.exceptions import AppException
from app.models.clan_member import ClanMember
from app.schemas.tree import TreeResponse
from app.services import tree as tree_service

router = APIRouter(tags=["Tree"])


@router.get("/{person_id}", response_model=TreeResponse)
async def get_family_tree(
    person_id: UUID,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_viewer),
) -> TreeResponse:
    result = await tree_service.get_family_tree_data(db, person_id, cm.clan_id)
    if not result:
        raise AppException("Root member not found or no data", status_code=404)
    return result


@router.get("/{person_id}/ancestors", response_model=TreeResponse)
async def get_ancestors_tree(
    person_id: UUID,
    max_depth: int = Query(default=DEFAULT_ANCESTOR_DEPTH, ge=1, le=MAX_TREE_DEPTH),
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_viewer),
) -> TreeResponse:
    result = await tree_service.get_ancestors_data(
        db, person_id, cm.clan_id, max_depth=max_depth
    )
    if not result:
        raise AppException("Root member not found or no data", status_code=404)
    return result


@router.get("/{person_id}/network", response_model=TreeResponse)
async def get_nuclear_network(
    person_id: UUID,
    max_depth: int = Query(default=DEFAULT_NETWORK_DEPTH, ge=1, le=MAX_TREE_DEPTH),
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_viewer),
) -> TreeResponse:
    result = await tree_service.get_network_data(
        db, person_id, cm.clan_id, max_depth=max_depth
    )
    if not result:
        raise AppException("Root member not found or no data", status_code=404)
    return result
