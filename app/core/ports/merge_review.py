from __future__ import annotations

from typing import Protocol
from uuid import UUID

from app.core.models.merge_candidates import (
    ApproveMergeCandidate,
    CreateMergeCandidate,
    MergeCandidateRecord,
    RejectMergeCandidate,
)


class MergeReviewPort(Protocol):
    async def list(
        self, *, skip: int = 0, limit: int = 100
    ) -> list[MergeCandidateRecord]:
        ...

    async def get(self, candidate_id: UUID) -> MergeCandidateRecord | None:
        ...

    async def create(self, data: CreateMergeCandidate) -> MergeCandidateRecord:
        ...

    async def approve(
        self,
        candidate_id: UUID,
        reviewed_by: UUID,
        data: ApproveMergeCandidate,
    ) -> MergeCandidateRecord:
        ...

    async def reject(
        self,
        candidate_id: UUID,
        reviewed_by: UUID,
        data: RejectMergeCandidate,
    ) -> MergeCandidateRecord:
        ...
