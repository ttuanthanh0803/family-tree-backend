from uuid import UUID

from pydantic import BaseModel

from app.entrypoints.api.schemas.member import MemberResponse
from app.entrypoints.api.schemas.relationship import RelationshipResponse


class TreeResponse(BaseModel):
    root_id: UUID
    members: list[MemberResponse]
    relationships: list[RelationshipResponse]
