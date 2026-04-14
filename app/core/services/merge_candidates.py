from __future__ import annotations

from uuid import UUID

from app.core.errors import NotFoundError
from app.core.models.merge_candidates import (
    ApproveMergeCandidate,
    MergeCandidateRecord,
    RejectMergeCandidate,
)
from app.core.ports.unit_of_work import UnitOfWorkPort


async def list_merge_candidates(
    uow: UnitOfWorkPort,
    *,
    skip: int = 0,
    limit: int = 100,
) -> list[MergeCandidateRecord]:
    return await uow.merge_candidates.list(skip=skip, limit=limit)


async def get_merge_candidate(
    uow: UnitOfWorkPort,
    candidate_id: UUID,
) -> MergeCandidateRecord:
    candidate = await uow.merge_candidates.get(candidate_id)
    if not candidate:
        raise NotFoundError("Merge candidate not found")
    return candidate


async def approve_merge_candidate(
    uow: UnitOfWorkPort,
    *,
    candidate_id: UUID,
    reviewed_by: UUID,
    data: ApproveMergeCandidate,
) -> MergeCandidateRecord:
    candidate = await uow.merge_candidates.get(candidate_id)
    if not candidate:
        raise NotFoundError("Merge candidate not found")
    record = await uow.merge_candidates.approve(candidate_id, reviewed_by, data)
    await uow.commit()
    return record


async def reject_merge_candidate(
    uow: UnitOfWorkPort,
    *,
    candidate_id: UUID,
    reviewed_by: UUID,
    data: RejectMergeCandidate,
) -> MergeCandidateRecord:
    candidate = await uow.merge_candidates.get(candidate_id)
    if not candidate:
        raise NotFoundError("Merge candidate not found")
    record = await uow.merge_candidates.reject(candidate_id, reviewed_by, data)
    await uow.commit()
    return record
