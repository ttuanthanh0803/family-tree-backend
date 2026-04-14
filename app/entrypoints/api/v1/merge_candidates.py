from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.core.models.merge_candidates import (
    ApproveMergeCandidate,
    RejectMergeCandidate,
)
from app.core.services import merge_candidates as merge_candidate_app
from app.entrypoints.api.dependencies import (
    CurrentUserDep,
    QueryClanOwnerDep,
    UnitOfWorkDep,
)
from app.entrypoints.api.mappers import to_merge_candidate_response
from app.entrypoints.api.schemas.merge_candidate import (
    ApproveMergeCandidateRequest,
    MergeCandidateResponse,
    RejectMergeCandidateRequest,
)
from app.entrypoints.api.v1.params import DEFAULT_LIST_LIMIT, MAX_PAGE_LIMIT

router = APIRouter(tags=["Merge Candidates"])

MergeCandidateSkip = Annotated[int, Query(ge=0)]
MergeCandidateLimit = Annotated[int, Query(ge=1, le=MAX_PAGE_LIMIT)]


@router.get("", response_model=list[MergeCandidateResponse])
async def read_merge_candidates(
    uow: UnitOfWorkDep,
    cm: QueryClanOwnerDep,
    skip: MergeCandidateSkip = 0,
    limit: MergeCandidateLimit = DEFAULT_LIST_LIMIT,
) -> list[MergeCandidateResponse]:
    candidates = await merge_candidate_app.list_merge_candidates(
        uow,
        skip=skip,
        limit=limit,
    )
    return [to_merge_candidate_response(item) for item in candidates]


@router.get("/{candidate_id}", response_model=MergeCandidateResponse)
async def read_merge_candidate(
    candidate_id: UUID,
    uow: UnitOfWorkDep,
    cm: QueryClanOwnerDep,
) -> MergeCandidateResponse:
    candidate = await merge_candidate_app.get_merge_candidate(uow, candidate_id)
    return to_merge_candidate_response(candidate)


@router.post("/{candidate_id}/approve", response_model=MergeCandidateResponse)
async def approve_merge_candidate(
    candidate_id: UUID,
    payload: ApproveMergeCandidateRequest,
    uow: UnitOfWorkDep,
    current_user: CurrentUserDep,
    cm: QueryClanOwnerDep,
) -> MergeCandidateResponse:
    candidate = await merge_candidate_app.approve_merge_candidate(
        uow,
        candidate_id=candidate_id,
        reviewed_by=current_user.id,
        data=ApproveMergeCandidate(
            canonical_person_id=payload.canonical_person_id,
            note=payload.note,
        ),
    )
    return to_merge_candidate_response(candidate)


@router.post("/{candidate_id}/reject", response_model=MergeCandidateResponse)
async def reject_merge_candidate(
    candidate_id: UUID,
    payload: RejectMergeCandidateRequest,
    uow: UnitOfWorkDep,
    current_user: CurrentUserDep,
    cm: QueryClanOwnerDep,
) -> MergeCandidateResponse:
    candidate = await merge_candidate_app.reject_merge_candidate(
        uow,
        candidate_id=candidate_id,
        reviewed_by=current_user.id,
        data=RejectMergeCandidate(note=payload.note),
    )
    return to_merge_candidate_response(candidate)
