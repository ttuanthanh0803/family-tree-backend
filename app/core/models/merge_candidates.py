from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class MergeCandidateRecord:
    id: UUID
    person_ids: list[UUID]
    reasons: list[str]
    status: str
    auto_merge_safe: bool
    created_at: datetime
    reviewed_at: datetime | None = None
    reviewed_by: UUID | None = None
    note: str | None = None


@dataclass(slots=True)
class CreateMergeCandidate:
    person_ids: list[UUID]
    reasons: list[str]
    auto_merge_safe: bool = False
    note: str | None = None


@dataclass(slots=True)
class ApproveMergeCandidate:
    canonical_person_id: UUID
    note: str | None = None


@dataclass(slots=True)
class RejectMergeCandidate:
    note: str | None = None
