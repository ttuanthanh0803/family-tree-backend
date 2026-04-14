from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class MergeCandidateResponse(BaseModel):
    id: UUID
    person_ids: list[UUID] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    status: str
    auto_merge_safe: bool
    created_at: datetime
    reviewed_at: datetime | None = None
    reviewed_by: UUID | None = None
    note: str | None = None


class ApproveMergeCandidateRequest(BaseModel):
    canonical_person_id: UUID
    note: str | None = None


class RejectMergeCandidateRequest(BaseModel):
    note: str | None = None
