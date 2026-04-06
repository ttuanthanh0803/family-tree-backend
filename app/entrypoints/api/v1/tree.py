from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.core.services import projections as projection_app
from app.entrypoints.api.dependencies import ClanViewerDep, UnitOfWorkDep
from app.entrypoints.api.mappers import to_tree_response
from app.entrypoints.api.schemas.tree import TreeResponse
from app.entrypoints.api.v1.params import (
    DEFAULT_ANCESTOR_DEPTH,
    DEFAULT_NETWORK_DEPTH,
    MAX_TREE_DEPTH,
)

router = APIRouter(tags=["Tree"])

AncestorDepth = Annotated[int, Query(ge=1, le=MAX_TREE_DEPTH)]
NetworkDepth = Annotated[int, Query(ge=1, le=MAX_TREE_DEPTH)]


@router.get("/{person_id}", response_model=TreeResponse)
async def get_family_tree(
    person_id: UUID,
    uow: UnitOfWorkDep,
    cm: ClanViewerDep,
) -> TreeResponse:
    tree = await projection_app.get_family_tree(uow, person_id, cm.clan_id)
    return to_tree_response(tree)


@router.get("/{person_id}/ancestors", response_model=TreeResponse)
async def get_ancestors_tree(
    person_id: UUID,
    uow: UnitOfWorkDep,
    cm: ClanViewerDep,
    max_depth: AncestorDepth = DEFAULT_ANCESTOR_DEPTH,
) -> TreeResponse:
    tree = await projection_app.get_ancestors_tree(
        uow,
        person_id,
        cm.clan_id,
        max_depth=max_depth,
    )
    return to_tree_response(tree)


@router.get("/{person_id}/network", response_model=TreeResponse)
async def get_nuclear_network(
    person_id: UUID,
    uow: UnitOfWorkDep,
    cm: ClanViewerDep,
    max_depth: NetworkDepth = DEFAULT_NETWORK_DEPTH,
) -> TreeResponse:
    tree = await projection_app.get_family_network(
        uow,
        person_id,
        cm.clan_id,
        max_depth=max_depth,
    )
    return to_tree_response(tree)
