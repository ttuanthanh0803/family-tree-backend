from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from schemas.tree_schema import TreeResponse
from services.tree_service import TreeService

from core.deps import require_member
from db.models.user import User

MAX_TREE_DEPTH = 10

router = APIRouter(prefix="/tree", tags=["Tree"])


@router.get("/{root_id}", response_model=TreeResponse)
async def get_family_tree(
    root_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_member)
) -> TreeResponse:
    tree_data = await TreeService.get_family_tree_data(db, root_id)
    if not tree_data:
        raise HTTPException(status_code=404, detail="Root member not found or tree is empty")
    return tree_data


@router.get("/{root_id}/ancestors", response_model=TreeResponse)
async def get_pedigree_tree(
    root_id: UUID,
    max_depth: int = Query(default=4, ge=1, le=MAX_TREE_DEPTH),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_member)
) -> TreeResponse:
    """
    Get the ancestors tree (Bên Nội & Bên Ngoại) up to max_depth (default: 4 for Cụ).
    Includes spouses of the ancestors.
    """
    tree_data = await TreeService.get_ancestors_data(db, root_id, max_depth)
    if not tree_data:
        raise HTTPException(status_code=404, detail="Root member not found")
    return tree_data


@router.get("/{root_id}/network", response_model=TreeResponse)
async def get_nuclear_network(
    root_id: UUID,
    max_depth: int = Query(default=2, ge=1, le=MAX_TREE_DEPTH),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_member)
) -> TreeResponse:
    """
    Get the bidirectional network around a person.
    max_depth 1 = Parents, Children, Spouses.
    max_depth 2 = Grandparents, Grandchildren, Siblings, Spouses' relatives.
    """
    tree_data = await TreeService.get_network_data(db, root_id, max_depth)
    if not tree_data:
        raise HTTPException(status_code=404, detail="Root member not found")
    return tree_data
